%undefine _debugsource_packages

# Telegram Desktop links every Rust dependency as one static library.
# There is no upstream repository for that crate. prepare.py generates it
# from these pins (unchanged from 7.3.0 through 7.4.7):
#
#   tlottie        https://github.com/dkaraush/tlottie       92df98dc209bc39b1e567ec74a8c86a0af5239de
#   wallet-engine  https://github.com/i582/wallet-engine     e59e0d89d7ee90c388bf36e3334c5b276f396697
#   patch          https://github.com/desktop-app/patches    b6ab1d68dcb0ddff1f03628c110efc24db123c87
#                  wallet-engine.patch
#
# 7.4.7 needs PrepareTransferRequest.gasless_messages and
# WalletClientError::UnsupportedSendMode. Both come from that newer
# wallet-engine patch. The engine and tlottie commits are the same.
#
# examples/ is omitted: those files are git-lfs screenshots and the library
# build does not read them. The three example diffs in the upstream patch
# are dropped with them. wallet-engine/rust-toolchain.toml is removed in
# %%prep so rustup does not try to download 1.96.1; cooker rustc is newer.
#
# The 7.4.7 patch does not change Cargo.toml or Cargo.lock, so the 7.3.0
# vendor tree is reused. Recreate it after a pin bump (network on the
# packager machine, never in rpmbuild):
#   cargo metadata --format-version 1 --filter-platform x86_64-unknown-linux-gnu
#   cargo metadata --format-version 1 --filter-platform aarch64-unknown-linux-gnu
#   cargo vendor --locked --sync "$PWD/../wallet-engine/bindgen/cpp/Cargo.toml" ../cargo-vendor
#   tar cJf tdesktop-rust-7.4.7-vendor.tar.xz cargo-vendor
#   abb store tdesktop-rust-7.4.7.tar.xz tdesktop-rust-7.4.7-vendor.tar.xz
#
# Bumping this package requires rebuilding telegram-desktop. The archive
# embeds the Rust standard library.

Name:		tdesktop-rust
Version:	7.4.7
Release:	1
Summary:	Rust static library for Telegram Desktop
License:	MIT and Apache-2.0
Group:		System/Libraries
URL:		https://github.com/telegramdesktop/tdesktop
Source0:	%{name}-%{version}.tar.xz
Source1:	%{name}-%{version}-vendor.tar.xz
# TON Connect gasless transfers for Telegram Desktop 7.4.7.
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
since 7.3.0. It contains tlottie (stickers and animated emoji) and
wallet-engine (the in-app TON wallet). Two separate Rust static
libraries would each embed a copy of the Rust runtime, and the linker
rejects that binary.

%prep
%autosetup -N -n %{name}-%{version} -a1
rm -f wallet-engine/rust-toolchain.toml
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
%license tlottie/LICENSE wallet-engine/LICENSE-MIT wallet-engine/LICENSE-APACHE
%{_libdir}/libtdesktop_rust.a
%{_includedir}/tlottie
%{_includedir}/wallet_engine
%{_libdir}/pkgconfig/tdesktop_rust.pc
