fn main() {
    if cfg!(target_os = "macos") && cfg!(feature = "python") {
        println!("cargo:rustc-cdylib-link-arg=-Wl,-undefined,dynamic_lookup");
    }
}
