#!/bin/sh
# Refresh the OFL-licensed Latin webfonts in an isolated directory.
set -eu
mkdir -p docs/fonts .film/fonts
for family in dm-sans dm-mono fraunces; do
  dir=".film/fonts/$family"
  mkdir -p "$dir"
  ( cd "$dir" && npm pack --ignore-scripts --silent "@fontsource/$family@5" && tar -xf ./*.tgz )
  cp "$dir"/package/LICENSE* "docs/fonts/$family-OFL.txt"
  case "$family" in
    fraunces) styles="400-italic";;
    dm-sans) styles="400-normal 700-normal";;
    dm-mono) styles="400-normal";;
  esac
  for style in $styles; do
    cp "$dir/package/files/$family-latin-$style.woff" "docs/fonts/$family-$style.woff"
  done
done
