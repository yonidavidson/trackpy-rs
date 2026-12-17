use numpy::{PyReadonlyArray2, PyUntypedArrayMethods};
use pyo3::{exceptions::PyValueError, prelude::*};
#[pyclass(name = "Linker")]
struct PyLinker(super::Linker);
#[pymethods]
impl PyLinker {
    #[new]
    fn new(radii: Vec<f64>, memory: u64) -> PyResult<Self> {
        super::Linker::new(&radii, memory)
            .map(Self)
            .map_err(PyValueError::new_err)
    }
    fn _sources(&self, frame: i64) -> PyResult<Vec<(u64, i64, Vec<f64>)>> {
        let live = self.0.eligible(frame).map_err(PyValueError::new_err)?;
        Ok(live
            .into_iter()
            .map(|s| (s.id, s.t, s.p[..self.0.dim].to_vec()))
            .collect())
    }
    #[pyo3(signature = (frame, coords, *, predicted=None, distances=None, adaptive=None))]
    fn step(
        &mut self,
        py: Python<'_>,
        frame: i64,
        coords: PyReadonlyArray2<'_, f64>,
        predicted: Option<PyReadonlyArray2<'_, f64>>,
        distances: Option<PyReadonlyArray2<'_, f64>>,
        adaptive: Option<(f64, f64)>,
    ) -> PyResult<Vec<u64>> {
        if coords.shape()[1] != self.0.dim {
            return Err(PyValueError::new_err("coordinate dimension changed"));
        }
        if predicted
            .as_ref()
            .is_some_and(|a| a.shape()[1] != self.0.dim)
            || distances
                .as_ref()
                .is_some_and(|a| a.shape()[1] != coords.shape()[0])
        {
            return Err(PyValueError::new_err(
                "invalid prediction or distance shape",
            ));
        }
        let data = coords.as_slice()?.to_vec();
        let predicted = predicted
            .map(|v| v.as_slice().map(<[f64]>::to_vec))
            .transpose()?;
        let distances = distances
            .map(|v| v.as_slice().map(<[f64]>::to_vec))
            .transpose()?;
        let opts = super::Options {
            predicted: predicted.as_deref(),
            distances: distances.as_deref(),
            adaptive: adaptive.map(|(stop, step)| super::Adaptive { stop, step }),
        };
        py.detach(|| self.0.advance(frame, &data, opts))
            .map_err(PyValueError::new_err)
    }
}
#[pymodule]
fn _native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    m.add_class::<PyLinker>()
}
