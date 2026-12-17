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
    fn step(
        &mut self,
        py: Python<'_>,
        frame: i64,
        coords: PyReadonlyArray2<'_, f64>,
    ) -> PyResult<Vec<u64>> {
        if coords.shape()[1] != self.0.dim {
            return Err(PyValueError::new_err("coordinate dimension changed"));
        }
        let data = coords.as_slice()?.to_vec();
        py.detach(|| self.0.step(frame, &data))
            .map_err(PyValueError::new_err)
    }
}
#[pymodule]
fn _native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    m.add_class::<PyLinker>()
}
