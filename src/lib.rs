//! Streaming particle linking for 2D and 3D detections.
#[cfg(feature = "python")]
mod python;
mod solver;
#[cfg(target_arch = "wasm32")]
mod web;
use std::collections::HashMap;
type Point = [f64; 3];
#[derive(Clone, Copy)]
struct Track {
    p: Point,
    id: u64,
    t: i64,
}
#[derive(Clone, Copy)]
struct Adaptive {
    stop: f64,
    step: f64,
}

#[derive(Default)]
struct Options<'a> {
    predicted: Option<&'a [f64]>,
    distances: Option<&'a [f64]>,
    adaptive: Option<Adaptive>,
}

/// One instance per movie. Retains only the last observation per live track.
pub struct Linker {
    scale: Point,
    dim: usize,
    memory: u64,
    next: u64,
    last: Option<i64>,
    live: Vec<Track>,
}
impl Linker {
    pub fn new(radii: &[f64], memory: u64) -> Result<Self, &'static str> {
        if !(2..=3).contains(&radii.len()) || radii.iter().any(|&x| !x.is_finite() || x <= 0.) {
            return Err("expected two or three positive, finite search radii");
        }
        let mut scale = [1.; 3];
        scale[..radii.len()].copy_from_slice(radii);
        Ok(Self {
            scale,
            dim: radii.len(),
            memory,
            next: 0,
            last: None,
            live: vec![],
        })
    }
    /// Flat, row-major coordinates. Frame gaps count toward memory.
    pub fn step(&mut self, t: i64, data: &[f64]) -> Result<Vec<u64>, &'static str> {
        self.advance(t, data, Options::default())
    }

    fn eligible(&self, t: i64) -> Result<Vec<Track>, &'static str> {
        if self.last.is_some_and(|old| t <= old) {
            return Err("frame numbers must strictly increase");
        }
        Ok(self
            .live
            .iter()
            .copied()
            .filter(|s| t.abs_diff(s.t) - 1 <= self.memory)
            .collect())
    }

    fn points(&self, data: &[f64]) -> Result<Vec<Point>, &'static str> {
        if !data.len().is_multiple_of(self.dim) {
            return Err("incomplete coordinate");
        }
        data.chunks_exact(self.dim)
            .map(|row| {
                let mut p = [0.; 3];
                for i in 0..self.dim {
                    p[i] = row[i];
                    if !p[i].is_finite() || (p[i] / self.scale[i]).abs() > 4.5e15 {
                        return Err("non-finite or out-of-range coordinate");
                    }
                }
                Ok(p)
            })
            .collect()
    }

    fn advance(
        &mut self,
        t: i64,
        data: &[f64],
        options: Options<'_>,
    ) -> Result<Vec<u64>, &'static str> {
        let dst = self.points(data)?;
        let src = self.eligible(t)?;
        // Predictions move only the search centers. Retain actual observations in memory.
        let centers = match options.predicted {
            Some(p) => self.points(p)?,
            None => src.iter().map(|s| s.p).collect(),
        };
        if centers.len() != src.len() {
            return Err("expected one prediction per source");
        }
        if let Some(d) = options.distances {
            if src.len().checked_mul(dst.len()) != Some(d.len())
                || d.iter().any(|&x| !x.is_finite() || x < 0.)
            {
                return Err("expected one finite nonnegative distance per pair");
            }
        }
        if let Some(a) = options.adaptive {
            if !(a.stop > 0. && a.stop <= 1. && a.step > 0. && a.step < 1.) {
                return Err("invalid adaptive search parameters");
            }
        }
        let links = self.match_frame(&centers, &dst, &options)?;
        let mut taken = vec![false; src.len()];
        let mut active = Vec::with_capacity(dst.len());
        let mut ids = Vec::with_capacity(dst.len());
        for (p, link) in dst.into_iter().zip(links) {
            let id = match link {
                Some(i) => {
                    taken[i] = true;
                    src[i].id
                }
                None => {
                    self.next += 1;
                    self.next - 1
                }
            };
            active.push(Track { p, id, t });
            ids.push(id);
        }
        for (s, used) in src.into_iter().zip(taken) {
            if !used && t.abs_diff(s.t) <= self.memory {
                active.push(s);
            }
        }
        self.last = Some(t);
        self.live = active;
        Ok(ids)
    }

    fn cell(&self, p: Point) -> [i64; 3] {
        std::array::from_fn(|i| (p[i] / self.scale[i]).floor() as i64)
    }
    fn match_frame(
        &self,
        src: &[Point],
        dst: &[Point],
        options: &Options<'_>,
    ) -> Result<Vec<Option<usize>>, &'static str> {
        let mut links = vec![None; dst.len()];
        if src.is_empty() || dst.is_empty() {
            return Ok(links);
        }
        let mut grid: HashMap<_, Vec<usize>> = HashMap::new();
        if options.distances.is_none() {
            grid.reserve(src.len());
            for (i, &p) in src.iter().enumerate() {
                grid.entry(self.cell(p)).or_default().push(i);
            }
        }
        let mut adj = vec![Vec::new(); src.len()];
        let mut reverse = vec![Vec::new(); dst.len()];
        let z = if self.dim == 3 { 1 } else { 0 };
        let mut candidates = Vec::new();
        for (j, &p) in dst.iter().enumerate() {
            candidates.clear();
            if let Some(distances) = options.distances {
                for i in 0..src.len() {
                    let d = distances[i * dst.len() + j] / self.scale[0];
                    if d <= 1. {
                        candidates.push((d * d, i));
                    }
                }
            } else {
                let [a, b, c] = self.cell(p);
                for x in a - 1..=a + 1 {
                    for y in b - 1..=b + 1 {
                        for k in c - z..=c + z {
                            if let Some(bucket) = grid.get(&[x, y, k]) {
                                for &i in bucket {
                                    let q = src[i];
                                    let d = ((p[0] - q[0]) / self.scale[0]).powi(2)
                                        + ((p[1] - q[1]) / self.scale[1]).powi(2)
                                        + ((p[2] - q[2]) / self.scale[2]).powi(2);
                                    if d <= 1. {
                                        candidates.push((d, i));
                                    }
                                }
                            }
                        }
                    }
                }
            }
            // Trackpy considers at most ten sources per destination.
            candidates.sort_unstable_by(|a, b| a.partial_cmp(b).unwrap());
            for &(d, i) in candidates.iter().take(10) {
                adj[i].push((j, d));
                reverse[j].push((i, d));
            }
        }

        // Reduce only oversized components. A smaller radius can split one group
        // into several, so recompute connectivity in both directions on each retry.
        let mut seen = vec![false; src.len()];
        let mut local = vec![usize::MAX; dst.len()];
        let mut rows = vec![];
        let mut cols = vec![];
        let mut pending = vec![((0..src.len()).collect::<Vec<_>>(), 1.0_f64, 0_u32)];
        while let Some((group, radius, attempts)) = pending.pop() {
            let limit = radius * radius;
            for &i in &group {
                seen[i] = false;
            }
            for start in group {
                if seen[start] || adj[start].is_empty() {
                    continue;
                }
                if adj[start].len() == 1 && reverse[adj[start][0].0].len() == 1 {
                    let (j, d) = adj[start][0];
                    if d <= limit {
                        links[j] = Some(start);
                    }
                    continue;
                }
                rows.clear();
                cols.clear();
                rows.push(start);
                seen[start] = true;
                let mut cursor = 0;
                while cursor < rows.len() {
                    let i = rows[cursor];
                    cursor += 1;
                    for &(j, d) in &adj[i] {
                        if d > limit || local[j] != usize::MAX {
                            continue;
                        }
                        local[j] = cols.len();
                        cols.push(j);
                        for &(other, d) in &reverse[j] {
                            if d <= limit && !seen[other] {
                                seen[other] = true;
                                rows.push(other);
                            }
                        }
                    }
                }
                if cols.is_empty() {
                    continue;
                }
                let transpose = rows.len() > cols.len();
                let n = rows.len().min(cols.len());
                let m = rows.len().max(cols.len());
                let too_large = n > 2048 || n.saturating_mul(m) > 8_000_000;
                if let Some(a) = options.adaptive.filter(|_| rows.len() > 15 || too_large) {
                    if radius <= a.stop || attempts >= 1024 || radius * a.step == radius {
                        return Err("oversized component at adaptive_stop or retry limit");
                    }
                    pending.push((rows.clone(), (radius * a.step).max(a.stop), attempts + 1));
                    for &j in &cols {
                        local[j] = usize::MAX;
                    }
                    continue;
                }
                if too_large {
                    return Err("assignment component too large; reduce search_range");
                }
                // Prefer an exact-boundary match over a missing edge at equal penalty.
                const MISSING: f64 = 1. + f64::EPSILON;
                let mut costs = vec![MISSING; n * m];
                for (r, &i) in rows.iter().enumerate() {
                    for &(j, d) in &adj[i] {
                        if d > limit {
                            continue;
                        }
                        let c = local[j];
                        costs[if transpose { c * m + r } else { r * m + c }] =
                            if limit == 0. { 0. } else { d / limit };
                    }
                }
                for (r, c) in solver::assign(&costs, n, m).into_iter().enumerate() {
                    if costs[r * m + c] < MISSING {
                        let (a, b) = if transpose { (c, r) } else { (r, c) };
                        links[cols[b]] = Some(rows[a]);
                    }
                }
                for &j in &cols {
                    local[j] = usize::MAX;
                }
            }
        }
        Ok(links)
    }
}
