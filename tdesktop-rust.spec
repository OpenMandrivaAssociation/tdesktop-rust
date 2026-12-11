%undefine _debugsource_packages

# Telegram Desktop links every Rust dependency as one static library.
# There is no upstream repository for that crate. prepare.py and
# snap/snapcraft.yaml generate it from these pins:
#
#   tlottie        https://github.com/dkaraush/tlottie       92df98dc209bc39b1e567ec74a8c86a0af5239de
#   wallet-engine  https://github.com/i582/wallet-engine     e59e0d89d7ee90c388bf36e3334c5b276f396697
#   tinyasr        https://github.com/dkaraush/tinyasr       e034289132667fa8e87dd8d474a4dc59d447b2dc
#   tinylid        https://github.com/dkaraush/tinylid       dc720ee2289ff0cbf5959a888294be1b928ac072
#   tmath          https://github.com/desktop-app/tmath       07d318749f99f6fb876d94191fb816595eb32eb3
#   tmarkdown      https://github.com/desktop-app/tmarkdown   dd7cf4866be733acc1e22becc257143f4720c198
#   patch          https://github.com/desktop-app/patches    76c76d462a1942d6fc82d7c41ead032b2719890e
#                  wallet-engine.patch
# Snap 7.5.3 pins patches 9fe617ab. That commit does not change
# tdesktop_rust or wallet-engine.patch relative to 76c76d4.
#
# tinyasr is include/ and src/ only. The speech models and the web wasm
# build are not compiled in. tinylid.bin.gz is not compiled in either.
# Both libraries load model bytes the caller passes in.
# tinylid dc720ee publishes no license file.
#
# wallet-engine/rust-toolchain.toml is removed in %%prep so rustup does
# not download a toolchain; cooker rustc is newer. The six library
# commits are unchanged from 7.5.2. The patches repo lock is not:
# url is 2.5.9 (RUSTSEC-2026-0592) and serde_json stays 1.0.157.
# tmath and tmarkdown are path crates with no crates.io dependencies.
#
# Bumping this package requires rebuilding telegram-desktop. The archive
# embeds the Rust standard library.

Name:		tdesktop-rust
Version:	7.5.3
Release:	1
Summary:	Rust static library for Telegram Desktop
License:	MIT and Apache-2.0 and GPLv3+ and OFL-1.1 and Knuth
Group:		System/Libraries
URL:		https://github.com/telegramdesktop/tdesktop
# Unpatched sources. %%prep applies wallet-engine.patch.
Source0:	%{name}-%{version}-src.tar.xz
Source1:	%{name}-%{version}-vendor.tar.xz
# TON Connect gasless transfers.
# desktop-app/patches wallet-engine.patch at 76c76d462a1942d6fc82d7c41ead032b2719890e,
# with the examples/ hunks removed. examples/ is not shipped.
# The kept hunks pin serde_json 1.0.157 and url 2.5.9 in wallet-engine.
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
speech), tmath (formula layout) and tmarkdown (Markdown). Two separate
Rust static libraries would each embed a copy of the Rust runtime, and
the linker rejects that binary.

%prep
%autosetup -N -n %{name}-%{version} -a1
rm -f wallet-engine/rust-toolchain.toml
# %%license installs by basename. tlottie, tinyasr, tmath and tmarkdown
# all ship a file named LICENSE.
cp -p tlottie/LICENSE tlottie-LICENSE
cp -p tinyasr/LICENSE tinyasr-LICENSE
cp -p tmath/LICENSE tmath-LICENSE
cp -p tmarkdown/LICENSE tmarkdown-LICENSE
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
# cmake find_path looks for tmath.h under a tmath/ suffix, then compiles
# tmath_replay.cpp and tmath_fonts.qrc from that same directory.
mkdir -p %{buildroot}%{_includedir}/tmath
cp -a tmath/replay/. %{buildroot}%{_includedir}/tmath/
install -D -m644 tmath/include/tmath.h %{buildroot}%{_includedir}/tmath/tmath.h
install -D -m644 tmarkdown/include/tmarkdown.h %{buildroot}%{_includedir}/tmarkdown/tmarkdown.h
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
%license tlottie-LICENSE wallet-engine/LICENSE-MIT wallet-engine/LICENSE-APACHE tinyasr-LICENSE tmath-LICENSE tmath/NOTICE tmarkdown-LICENSE tmath/replay/fonts/licences/OFL.txt tmath/replay/fonts/licences/Knuth_License.txt tmath/replay/fonts/licences/License_for_dsrom.txt
%{_libdir}/libtdesktop_rust.a
%{_includedir}/tlottie
%{_includedir}/tinyasr
%{_includedir}/tinylid
%{_includedir}/tmath
%{_includedir}/tmarkdown
%{_includedir}/wallet_engine
%{_libdir}/pkgconfig/tdesktop_rust.pc
