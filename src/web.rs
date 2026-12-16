//! Single-movie, 2D interface for the small, bundled browser experiment.
//! The host writes x/y pairs, calls advance, then copies the returned IDs
//! before the next call. Only the fixed input and output buffers cross the ABI.
use super::Linker;
use std::cell::RefCell;

const LIMIT: usize = 256;

struct Movie {
    engine: Option<Linker>,
    xy: [f64; 2 * LIMIT],
    ids: [u32; LIMIT],
}

thread_local! {
    static MOVIE: RefCell<Movie> = const { RefCell::new(Movie {
        engine: None,
        xy: [0.; 2 * LIMIT],
        ids: [0; LIMIT],
    }) };
}

#[no_mangle]
pub extern "C" fn reset(radius: f64, memory: u32) -> *mut f64 {
    MOVIE.with_borrow_mut(|movie| {
        movie.engine = Linker::new(&[radius; 2], memory.into()).ok();
        match movie.engine {
            Some(_) => movie.xy.as_mut_ptr(),
            None => std::ptr::null_mut(),
        }
    })
}

#[no_mangle]
pub extern "C" fn advance(frame: u32, count: usize) -> *const u32 {
    MOVIE.with_borrow_mut(|movie| {
        let Some(linker) = movie.engine.as_mut() else {
            return std::ptr::null();
        };
        if count > LIMIT || linker.next + count as u64 > u32::MAX as u64 {
            return std::ptr::null();
        }
        let Ok(ids) = linker.step(frame.into(), &movie.xy[..count * 2]) else {
            return std::ptr::null();
        };
        for (dst, id) in movie.ids.iter_mut().zip(ids) {
            *dst = id as u32;
        }
        movie.ids.as_ptr()
    })
}
