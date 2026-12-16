// Rectangular Hungarian algorithm. Each row is assigned one distinct column.
// A cost of 1 represents a lost source. Rows are the smaller partition.
pub(crate) fn assign(cost: &[f64], n: usize, m: usize) -> Vec<usize> {
    debug_assert!(n <= m && n * m == cost.len());
    let mut u = vec![0.; n + 1];
    let mut v = vec![0.; m + 1];
    let mut owner = vec![0; m + 1];
    let mut parent = vec![0; m + 1];
    let mut slack = vec![0.; m + 1];
    let mut seen = vec![false; m + 1];
    for row in 1..=n {
        owner[0] = row;
        slack.fill(f64::INFINITY);
        seen.fill(false);
        let mut j = 0;
        loop {
            seen[j] = true;
            let i = owner[j];
            let mut delta = f64::INFINITY;
            let mut k = 0;
            for c in 1..=m {
                if seen[c] {
                    continue;
                }
                let d = cost[(i - 1) * m + c - 1] - u[i] - v[c];
                if d < slack[c] {
                    slack[c] = d;
                    parent[c] = j;
                }
                if slack[c] < delta {
                    delta = slack[c];
                    k = c;
                }
            }
            for c in 0..=m {
                if seen[c] {
                    u[owner[c]] += delta;
                    v[c] -= delta;
                } else {
                    slack[c] -= delta;
                }
            }
            j = k;
            if owner[j] == 0 {
                break;
            }
        }
        while j != 0 {
            let k = parent[j];
            owner[j] = owner[k];
            j = k;
        }
    }
    let mut result = vec![0; n];
    for j in 1..=m {
        if owner[j] > 0 {
            result[owner[j] - 1] = j - 1;
        }
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;
    fn brute(a: &[f64], m: usize, used: u32) -> f64 {
        if a.is_empty() {
            return 0.;
        }
        (0..m)
            .filter(|&j| used & (1 << j) == 0)
            .map(|j| a[j] + brute(&a[m..], m, used | (1 << j)))
            .fold(f64::INFINITY, f64::min)
    }
    #[test]
    fn compare_exhaustive() {
        let mut seed = 37u64;
        for n in 1..=5 {
            for m in n..=6 {
                for _ in 0..100 {
                    let a: Vec<_> = (0..n * m)
                        .map(|_| {
                            seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1);
                            (seed >> 60) as f64 / 16.
                        })
                        .collect();
                    let got: f64 = assign(&a, n, m)
                        .iter()
                        .enumerate()
                        .map(|(i, j)| a[i * m + j])
                        .sum();
                    assert_eq!(got, brute(&a, m, 0));
                }
            }
        }
    }
}
