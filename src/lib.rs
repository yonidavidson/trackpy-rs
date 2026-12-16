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
        if self.last.is_some_and(|old| t <= old) {
            return Err("frame numbers must strictly increase");
        }
        if !data.len().is_multiple_of(self.dim) {
            return Err("incomplete coordinate");
        }
        let mut dst = Vec::with_capacity(data.len() / self.dim);
        for row in data.chunks_exact(self.dim) {
            let mut p = [0.; 3];
            for i in 0..self.dim {
                p[i] = row[i] / self.scale[i];
                if !p[i].is_finite() || p[i].abs() > 4.5e15 {
                    return Err("non-finite or out-of-range coordinate");
                }
            }
            dst.push(p);
        }
        let src: Vec<_> = self
            .live
            .iter()
            .copied()
            .filter(|s| t.abs_diff(s.t) - 1 <= self.memory)
            .collect();
        let links = match_frame(&src, &dst, self.dim)?;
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
}

fn cell(p: Point) -> [i64; 3] {
    p.map(|x| x.floor() as i64)
}
fn match_frame(
    src: &[Track],
    dst: &[Point],
    dim: usize,
) -> Result<Vec<Option<usize>>, &'static str> {
    let mut links = vec![None; dst.len()];
    if src.is_empty() || dst.is_empty() {
        return Ok(links);
    }
    let mut grid: HashMap<_, Vec<usize>> = HashMap::with_capacity(src.len());
    for (i, s) in src.iter().enumerate() {
        grid.entry(cell(s.p)).or_default().push(i);
    }
    let mut adj = vec![Vec::new(); src.len()];
    let mut reverse = vec![Vec::new(); dst.len()];
    let z = if dim == 3 { 1 } else { 0 };
    let mut candidates = Vec::new();
    for (j, &p) in dst.iter().enumerate() {
        candidates.clear();
        let [a, b, c] = cell(p);
        for x in a - 1..=a + 1 {
            for y in b - 1..=b + 1 {
                for k in c - z..=c + z {
                    if let Some(bucket) = grid.get(&[x, y, k]) {
                        for &i in bucket {
                            let q = src[i].p;
                            let d = (p[0] - q[0]).powi(2)
                                + (p[1] - q[1]).powi(2)
                                + (p[2] - q[2]).powi(2);
                            if d < 1. {
                                candidates.push((d, i));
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
            reverse[j].push(i);
        }
    }
    // Traverse each independent bipartite component only once.
    let mut seen = vec![false; src.len()];
    let mut local = vec![usize::MAX; dst.len()];
    let mut rows = vec![];
    let mut cols = vec![];
    for start in 0..src.len() {
        if seen[start] || adj[start].is_empty() {
            continue;
        }
        if adj[start].len() == 1 && reverse[adj[start][0].0].len() == 1 {
            links[adj[start][0].0] = Some(start);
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
            for &(j, _) in &adj[i] {
                if local[j] != usize::MAX {
                    continue;
                }
                local[j] = cols.len();
                cols.push(j);
                for &other in &reverse[j] {
                    if !seen[other] {
                        seen[other] = true;
                        rows.push(other);
                    }
                }
            }
        }
        let transpose = rows.len() > cols.len();
        let n = rows.len().min(cols.len());
        let m = rows.len().max(cols.len());
        if n > 2048 || n.saturating_mul(m) > 8_000_000 {
            return Err("assignment component too large; reduce search_range");
        }
        let mut costs = vec![1.; n * m];
        for (r, &i) in rows.iter().enumerate() {
            for &(j, d) in &adj[i] {
                let c = local[j];
                costs[if transpose { c * m + r } else { r * m + c }] = d;
            }
        }
        for (r, c) in solver::assign(&costs, n, m).into_iter().enumerate() {
            if costs[r * m + c] < 1. {
                let (a, b) = if transpose { (c, r) } else { (r, c) };
                links[cols[b]] = Some(rows[a]);
            }
        }
    }
    Ok(links)
}
