#!/usr/bin/env bash

set -Eeuo pipefail

usage() {
  cat <<'EOF'
Convert photos for the Inky photoframe in parallel.

Usage: convert-photos.sh [options]

Options:
  -j, --jobs NUMBER       Maximum concurrent conversions (default: 2)
  -i, --input-dir DIR     Input folder (default: ~/Pictures/photoframe/original)
  -o, --output-dir DIR    Output folder (default: ~/Pictures/photoframe/converted)
  -h, --help              Show this help

Existing *_optimized.png files are skipped. Images are converted to 800x480
landscape using cut mode and the default Floyd-Steinberg dithering.
EOF
}

die() {
  printf 'Error: %s\n' "$*" >&2
  exit 2
}

jobs=2
input_dir="$HOME/Pictures/photoframe/original"
output_dir="$HOME/Pictures/photoframe/converted"

while (($#)); do
  case "$1" in
    -j|--jobs)
      (($# >= 2)) || die "missing value for $1"
      jobs=$2
      shift 2
      ;;
    --jobs=*)
      jobs=${1#*=}
      shift
      ;;
    -i|--input-dir)
      (($# >= 2)) || die "missing value for $1"
      input_dir=$2
      shift 2
      ;;
    --input-dir=*)
      input_dir=${1#*=}
      shift
      ;;
    -o|--output-dir)
      (($# >= 2)) || die "missing value for $1"
      output_dir=$2
      shift 2
      ;;
    --output-dir=*)
      output_dir=${1#*=}
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      (($# == 0)) || die "unexpected positional arguments"
      ;;
    *)
      die "unknown option: $1"
      ;;
  esac
done

[[ $jobs =~ ^[1-9][0-9]*$ ]] || die "jobs must be a positive integer"
[[ -d $input_dir ]] || die "input folder does not exist: $input_dir"
command -v parallel >/dev/null 2>&1 || die "GNU parallel is required"
command -v uv >/dev/null 2>&1 || die "uv is required"

input_dir=$(cd -- "$input_dir" && pwd)
project_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
mkdir -p -- "$output_dir"
output_dir=$(cd -- "$output_dir" && pwd)

images=()
while IFS= read -r -d '' image; do
  images+=("$image")
done < <(
  find "$input_dir" -maxdepth 1 -type f \
    \( -iname '*.jpg' -o -iname '*.jpeg' \) -print0
)
((${#images[@]} > 0)) || die "no JPG or JPEG images found in: $input_dir"

export INKY_PHOTOFRAME_PROJECT_DIR=$project_dir
export INKY_PHOTOFRAME_OUTPUT_DIR=$output_dir

printf 'Converting %d image(s) with up to %s parallel job(s).\n' \
  "${#images[@]}" "$jobs"

printf '%s\0' "${images[@]}" |
  parallel --null --jobs "$jobs" --will-cite --halt soon,fail=1 '
    input={}
    filename=${input##*/}
    stem=${filename%.*}
    output="$INKY_PHOTOFRAME_OUTPUT_DIR/${stem}_optimized.png"
    if [[ -e "$output" ]]; then
      printf "Skipping existing: %s\n" "$output"
    else
      uv run --project "$INKY_PHOTOFRAME_PROJECT_DIR" inky-photoframe convert "$input" \
        --orientation landscape --mode cut --size 800x480 --output "$output"
    fi
  '
