#!/usr/bin/env python3
"""
YouTube Audio Downloader and Extractor

This script downloads audio from a YouTube video and extracts a specified portion.

Requirements:
pip install yt-dlp pydub

For pydub to work with various audio formats, you may also need:
- ffmpeg (recommended): pip install pydub[scipy] or install ffmpeg separately
"""

import os
import sys
from pathlib import Path
import yt_dlp
from pydub import AudioSegment


def sanitize_filename(filename):
    """
    Sanitize filename by removing/replacing invalid characters.
    
    Args:
        filename (str): Original filename
    
    Returns:
        str: Sanitized filename
    """
    # Characters that are invalid in filenames
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename


def check_existing_file(title, output_dir="downloads"):
    """
    Check if a file with similar title already exists.
    
    Args:
        title (str): Video title to search for
        output_dir (str): Directory to search in
    
    Returns:
        str or None: Path to existing file if found, None otherwise
    """
    if not Path(output_dir).exists():
        return None
    
    sanitized_title = sanitize_filename(title)
    
    # Common audio extensions
    audio_extensions = ['.mp3', '.m4a', '.webm', '.ogg', '.wav']
    
    for file_path in Path(output_dir).glob("*"):
        if file_path.is_file():
            file_stem = file_path.stem
            # Check if the file name contains the title (case insensitive)
            if sanitized_title.lower() in file_stem.lower() or file_stem.lower() in sanitized_title.lower():
                if file_path.suffix.lower() in audio_extensions:
                    return str(file_path)
    
    return None


def download_youtube_audio(url, output_dir="downloads"):
    """
    Download audio from YouTube video, or use existing file if found.
    
    Args:
        url (str): YouTube video URL
        output_dir (str): Directory to save the audio file
    
    Returns:
        str: Path to the audio file (downloaded or existing)
    """
    # Create output directory if it doesn't exist
    Path(output_dir).mkdir(exist_ok=True)
    
    try:
        # Get video info first (without downloading)
        ydl_opts_info = {'quiet': True}
        with yt_dlp.YoutubeDL(ydl_opts_info) as ydl:
            info = ydl.extract_info(url, download=False)
            title = info.get('title', 'Unknown')
            video_id = info.get('id', 'unknown')
            
        print(f"Video title: {title}")
        
        # Check if file already exists
        existing_file = check_existing_file(title, output_dir)
        if existing_file:
            print(f"✅ Found existing file: {existing_file}")
            print("Using existing file instead of re-downloading.")
            return existing_file
        
        # If no existing file found, download it
        print(f"📥 No existing file found. Downloading: {title}")
        
        # Configure yt-dlp options for download
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': f'{output_dir}/%(title)s.%(ext)s',
            'extractaudio': True,
            'audioformat': 'mp3',
            'audioquality': '192K',
            'restrictfilenames': True,  # Use safe filenames
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Download the audio
            ydl.download([url])
            
            # Find the downloaded file
            sanitized_title = sanitize_filename(title)
            for file in Path(output_dir).glob("*"):
                if file.is_file() and (sanitized_title.lower() in file.name.lower() or video_id in file.name):
                    print(f"✅ Downloaded: {file}")
                    return str(file)
            
            # If not found by title/ID, get the most recent file
            files = [f for f in Path(output_dir).glob("*") if f.is_file()]
            if files:
                latest_file = max(files, key=os.path.getctime)
                print(f"✅ Downloaded: {latest_file}")
                return str(latest_file)
                
    except Exception as e:
        print(f"❌ Error downloading audio: {e}")
        return None


def extract_audio_portion(input_file, start_time, end_time, output_file=None):
    """
    Extract a portion of an audio file.
    
    Args:
        input_file (str): Path to input audio file
        start_time (str): Start time in format "MM:SS" or "HH:MM:SS"
        end_time (str): End time in format "MM:SS" or "HH:MM:SS"
        output_file (str, optional): Path for output file. Auto-generated if None.
    
    Returns:
        str: Path to the extracted audio file
    """
    try:
        # Load the audio file
        audio = AudioSegment.from_file(input_file)
        
        # Convert time strings to milliseconds
        start_ms = time_to_ms(start_time)
        end_ms = time_to_ms(end_time)
        
        # Validate times
        if start_ms >= end_ms:
            raise ValueError("Start time must be less than end time")
        
        if end_ms > len(audio):
            print(f"Warning: End time exceeds audio length ({len(audio)}ms). Using audio length.")
            end_ms = len(audio)
        
        # Extract the portion
        extracted = audio[start_ms:end_ms]
        
        # Generate output filename if not provided
        if output_file is None:
            input_path = Path(input_file)
            output_file = f"{input_path.stem}_extracted_{start_time.replace(':', '')}-{end_time.replace(':', '')}{input_path.suffix}"
        
        # Export the extracted portion
        extracted.export(output_file, format="mp3")
        print(f"Extracted audio saved as: {output_file}")
        
        return output_file
        
    except Exception as e:
        print(f"Error extracting audio portion: {e}")
        return None


def time_to_ms(time_str):
    """
    Convert time string to milliseconds.
    
    Args:
        time_str (str): Time in format "MM:SS" or "HH:MM:SS"
    
    Returns:
        int: Time in milliseconds
    """
    parts = time_str.split(':')
    
    if len(parts) == 2:  # MM:SS
        minutes, seconds = map(int, parts)
        hours = 0
    elif len(parts) == 3:  # HH:MM:SS
        hours, minutes, seconds = map(int, parts)
    else:
        raise ValueError("Time format should be MM:SS or HH:MM:SS")
    
    total_seconds = hours * 3600 + minutes * 60 + seconds
    return total_seconds * 1000


def main():
    """
    Main function to run the script with command line arguments or interactively.
    """
    if len(sys.argv) == 4:
        # Command line usage
        url = sys.argv[1]
        start_time = sys.argv[2]
        end_time = sys.argv[3]
    else:
        # Interactive usage
        print("YouTube Audio Downloader and Extractor")
        print("=" * 40)
        
        url = input("Enter YouTube URL: ").strip()
        start_time = input("Enter start time (MM:SS or HH:MM:SS): ").strip()
        end_time = input("Enter end time (MM:SS or HH:MM:SS): ").strip()
    
    if not url or not start_time or not end_time:
        print("Error: All parameters are required")
        print("Usage: python script.py <youtube_url> <start_time> <end_time>")
        print("Example: python script.py 'https://youtube.com/watch?v=...' '1:30' '2:45'")
        return
    
    print(f"\nProcessing video: {url}")
    print(f"Extracting from {start_time} to {end_time}")
    
    # Download the audio (or use existing file)
    print("\nStep 1: Checking for existing file or downloading audio...")
    audio_file = download_youtube_audio(url)
    
    if not audio_file:
        print("❌ Failed to get audio file")
        return
    
    if "existing file" not in audio_file:
        print(f"Audio file ready: {audio_file}")
    
    # Extract the portion
    print(f"\nStep 2: Extracting portion ({start_time} to {end_time})...")
    extracted_file = extract_audio_portion(audio_file, start_time, end_time)
    
    if extracted_file:
        print(f"\n✅ Success! Extracted audio saved as: {extracted_file}")
    else:
        print("❌ Failed to extract audio portion")


if __name__ == "__main__":
    main()
