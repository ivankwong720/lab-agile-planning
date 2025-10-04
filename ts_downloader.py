import os
import sys
import argparse
import requests
import subprocess
import shutil
from urllib.parse import urljoin

def main():
    """
    Main function to handle the downloading and merging of .ts files.
    """
    parser = argparse.ArgumentParser(description="Download and merge .ts files from a M3U8 playlist.")
    parser.add_argument("m3u8_url", help="URL of the M3U8 playlist.")
    parser.add_argument("-o", "--output", help="Name of the output MP4 file.", default="output.mp4")
    args = parser.parse_args()

    print(f"M3U8 URL: {args.m3u8_url}")
    print(f"Output file: {args.output}")

    ts_urls = get_ts_urls(args.m3u8_url)
    if not ts_urls:
        print("No .ts files found in the M3U8 playlist.")
        sys.exit(1)

    print(f"Found {len(ts_urls)} .ts files.")

    temp_dir = "temp_ts_files"
    os.makedirs(temp_dir, exist_ok=True)

    download_ts_files(ts_urls, temp_dir)

    merged_ts_path = os.path.join(temp_dir, "merged.ts")
    merge_ts_files(temp_dir, merged_ts_path)
    print(f"All .ts files have been merged into {merged_ts_path}")

    if not is_ffmpeg_installed():
        print("Error: ffmpeg is not installed. Please install ffmpeg to continue.")
        sys.exit(1)

    try:
        convert_to_mp4(merged_ts_path, args.output)
    finally:
        print(f"Cleaning up temporary directory: {temp_dir}")
        shutil.rmtree(temp_dir)

def is_ffmpeg_installed():
    """
    Checks if ffmpeg is installed and available in the system's PATH.
    """
    try:
        subprocess.run(["ffmpeg", "-version"], check=True, capture_output=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False

def convert_to_mp4(input_path, output_path):
    """
    Converts a .ts file to .mp4 using ffmpeg.
    """
    print(f"Converting {input_path} to {output_path}...")
    try:
        subprocess.run(
            ["ffmpeg", "-i", input_path, "-c", "copy", output_path],
            check=True,
            capture_output=True
        )
        print("Conversion successful.")
    except subprocess.CalledProcessError as e:
        print(f"Error during ffmpeg conversion: {e}")
        print(f"ffmpeg stdout: {e.stdout.decode()}")
        print(f"ffmpeg stderr: {e.stderr.decode()}")
        sys.exit(1)

def merge_ts_files(temp_dir, output_path):
    """
    Merges all .ts files in a directory into a single file.
    """
    ts_files = sorted([f for f in os.listdir(temp_dir) if f.endswith(".ts")])

    with open(output_path, "wb") as merged_file:
        for ts_file in ts_files:
            filepath = os.path.join(temp_dir, ts_file)
            with open(filepath, "rb") as f:
                merged_file.write(f.read())
            print(f"Merged {ts_file}")

def download_ts_files(ts_urls, temp_dir):
    """
    Downloads .ts files from a list of URLs into a temporary directory.
    """
    for i, url in enumerate(ts_urls):
        try:
            response = requests.get(url, timeout=10, stream=True)
            response.raise_for_status()

            filename = f"{i:05d}.ts"
            filepath = os.path.join(temp_dir, filename)

            with open(filepath, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            print(f"Downloaded {filename} ({i+1}/{len(ts_urls)})")
        except requests.exceptions.RequestException as e:
            print(f"Error downloading {url}: {e}")
            # Decide if we should continue or exit. For now, let's just print and continue.
            pass

def get_ts_urls(m3u8_url):
    """
    Fetches and parses the M3U8 playlist to extract .ts file URLs.
    """
    try:
        response = requests.get(m3u8_url, timeout=10)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching M3U8 playlist: {e}")
        return []

    lines = response.text.splitlines()
    ts_urls = []
    for line in lines:
        line = line.strip()
        if line and not line.startswith("#") and line.endswith(".ts"):
            ts_urls.append(urljoin(m3u8_url, line))

    return ts_urls

if __name__ == "__main__":
    main()