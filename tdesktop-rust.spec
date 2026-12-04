%undefine _debugsource_packages

# Telegram Desktop links every Rust dependency as one static library.
# There is no upstream repository for that crate. prepare.py and
# snap/snapcraft.yaml generate it from these pins:
#
#   tlottie        https://github.com/dkaraush/tlottie       92df98dc209bc39b1e567ec74a8c86a0af5239de
#   wallet-engine  https://github.com/i582/wallet-engine     e59e0d89d7ee90c388bf36e3334c5b276f396697
#   tinyasr        https://github.com/dkaraush/tinyasr       e034289132667fa8e87dd8d474a4dc59d447b2dc
#   tinylid        https://github.com/dkaraush/tinylid       dc720ee2289ff0cbf5959a888294be1b928ac072
#   patch          https://github.com/desktop-app/patches    b6ab1d68dcb0ddff1f03628c110efc24db123c87
#                  wallet-engine.patch
#
# tinyasr is include/ and src/ only. The speech models and the web wasm
# build are not compiled in. tinylid.bin.gz is not compiled in either.
# Both libraries load model bytes the caller passes in.
# tinylid dc720ee publishes no license file.
#
# wallet-engine/rust-toolchain.toml is removed in %%prep so rustup does
# not download a toolchain; cooker rustc is newer. The wallet-engine patch
# does not change Cargo.toml or Cargo.lock. Registry crates are unchanged
# from 7.4.7, so that vendor tree is reused.
#
# Bumping this package requires rebuilding telegram-desktop. The archive
# embeds the Rust standard library.

Name:		tdesktop-rust
Version:	7.5.0
Release:	1
Summary:	Rust static library for Telegram Desktop
License:	MIT and Apache-2.0 and GPLv3+
Group:		System/Libraries
URL:		https://github.com/telegramdesktop/tdesktop
Source0:	%{name}-%{version}.tar.xz
Source1:	%{name}-%{version}-vendor.tar.xz
# TON Connect gasless transfers.
# desktop-app/patches wallet-engine.patch at b6ab1d68dcb0, with the
# examples/ hunks removed. examples/ is not shipped.
Patch0:		wallet-engine.patch
BuildRequires:	cargo
BuildRequires:	rust
BuildRequires:	binutils
# Same tlottie.h path as the 7.2.x tlottie package.
Conflicts:	tlottie

%description
tdesktop-rust is the single Rust static library Telegram Desktop links
since 7.3.0. It contains tlottie (stickers and animated emoji),
wallet-engine (the in-app TON wallet), tinyasr and tinylid (on-device
speech). Two separate Rust static libraries would each embed a copy of
the Rust runtime, and the linker rejects that binary.

%prep
%autosetup -N -n %{name}-%{version} -a1
rm -f wallet-engine/rust-toolchain.toml
# %%license installs by basename. tlottie and tinyasr both ship LICENSE.
cp -p tlottie/LICENSE tlottie-LICENSE
cp -p tinyasr/LICENSE tinyasr-LICENSE
patch -d wallet-engine -p1 --fuzz=0 -i %{_sourcedir}/wallet-engine.patch
mkdir -p .cargo
cat > .cargo/config.toml << 'EOF'
[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "cargo-vendor"

[net]
offline = true
EOF

%build
export CARGO_HOME="$PWD/.cargo-home"
export CARGO_NET_OFFLINE=true
cd tdesktop_rust
cargo rustc --offline --locked --lib --release \
	--crate-type staticlib --crate-type cdylib \
	-- --print native-static-libs
mkdir -p ../out/wallet_engine
cargo run --offline --locked \
	--manifest-path ../wallet-engine/bindgen/cpp/bindgen/Cargo.toml -- \
	--library --out-dir ../out/wallet_engine \
	target/release/libtdesktop_rust.so
objcopy --strip-debug target/release/libtdesktop_rust.a

%install
install -D -m644 tdesktop_rust/target/release/libtdesktop_rust.a %{buildroot}%{_libdir}/libtdesktop_rust.a
install -D -m644 tlottie/include/tlottie.h %{buildroot}%{_includedir}/tlottie/tlottie.h
install -D -m644 tinyasr/include/tinyasr.h %{buildroot}%{_includedir}/tinyasr/tinyasr.h
install -D -m644 tinylid/include/tinylid.h %{buildroot}%{_includedir}/tinylid/tinylid.h
install -D -m644 out/wallet_engine/wallet_engine.hpp %{buildroot}%{_includedir}/wallet_engine/wallet_engine.hpp
install -D -m644 out/wallet_engine/wallet_engine.cpp %{buildroot}%{_includedir}/wallet_engine/wallet_engine.cpp
install -D -m644 out/wallet_engine/wallet_engine_scaffolding.hpp %{buildroot}%{_includedir}/wallet_engine/wallet_engine_scaffolding.hpp
cat > tdesktop_rust.pc << EOF
prefix=%{_prefix}
exec_prefix=%{_prefix}
libdir=%{_libdir}
includedir=%{_includedir}

Name: tdesktop_rust
Description: Telegram Desktop Rust static library
Version: %{version}
Libs: -L\${libdir} -ltdesktop_rust
Cflags: -I\${includedir}
EOF
install -D -m644 tdesktop_rust.pc %{buildroot}%{_libdir}/pkgconfig/tdesktop_rust.pc

%files
%license tlottie-LICENSE wallet-engine/LICENSE-MIT wallet-engine/LICENSE-APACHE tinyasr-LICENSE
%{_libdir}/libtdesktop_rust.a
%{_includedir}/tlottie
%{_includedir}/tinyasr
%{_includedir}/tinylid
%{_includedir}/wallet_engine
%{_libdir}/pkgconfig/tdesktop_rust.pc
