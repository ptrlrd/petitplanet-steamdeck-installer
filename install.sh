#!/bin/sh
set -eu

ARCHIVE_URL="https://codeload.github.com/ptrlrd/petitplanet-steamdeck-installer/tar.gz/refs/heads/main"

run_from_checkout() {
    [ -f "$0" ] && [ -d "$(dirname "$0")/petit_planet_deck" ]
}

download_into() {
    curl -fsSL "$ARCHIVE_URL" | tar -xz -C "$1" --strip-components=1
}

run_setup_in() {
    directory=$1
    shift
    cd "$directory"
    python3 -m petit_planet_deck "$@"
}

main() {
    if run_from_checkout; then
        run_setup_in "$(dirname "$(readlink -f "$0")")" "$@"
        return
    fi
    workspace=$(mktemp -d)
    trap 'rm -rf "$workspace"' EXIT
    download_into "$workspace"
    run_setup_in "$workspace" "$@"
}

main "$@"
