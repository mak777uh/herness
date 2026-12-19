#!/usr/bin/env bash
set -e
cd /mnt/c/111/herness/core-rs
export CARGO_NET_OFFLINE=true
export VERUS_TC=/root/.rustup/toolchains/1.99.1-x86_64-unknown-linux-gnu
rustup run stable cargo test --release --lib loopmod::tests
rustup run stable cargo test --release --lib model::tests
rustup run stable cargo test --release --test t157_big_task
rustup run stable cargo test --release --lib head::tests
