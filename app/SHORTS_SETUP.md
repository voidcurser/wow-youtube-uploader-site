# YouTube Uploader: games, Shorts and thumbnails

The recording popup supports WoW Retail, WoW Forever, and Azeroth Survivors.
Select the game and upload format independently.

- **Video:** upload the original recording as a regular video.
- **Short - convert to vertical:** produce a temporary 1080x1920 video with
  uncropped gameplay over a blurred background. The source must be at most
  179 seconds long.
- **Short - already edited:** upload an existing square or vertical MP4 of
  at most 180 seconds without rendering, cropping, or re-encoding. Enter a
  title and optional description. YouTube classifies eligible videos as Shorts.

Install FFmpeg and FFprobe on Windows PATH (or place both executables beside
uploader.py). Restart the uploader after changing PATH. FFprobe validates
already-edited Shorts without modifying them.

## Thumbnails

Choose a JPEG or PNG using **Choose image...** to override the default.
The uploader makes a job-owned copy and never deletes the selected source
image. Without a custom image, the existing game-specific thumbnail logic
applies to regular uploads; YouTube chooses a frame for Shorts and Azeroth
Survivors videos.

For a custom Short thumbnail, YouTube requires processing to finish before
the thumbnail can be applied. The app requests a separate, one-time read-only
Google authorization for processing status; use the same channel as the
existing uploader. The existing upload authorization remains unchanged.
Pending thumbnail jobs persist across restarts and retry the thumbnail only,
never the video. A Short and its job-owned image are retained until thumbnail
success. Channel eligibility and YouTube API acceptance still apply.

## Recording recovery

The watcher scans for missed MP4 recordings every 10 seconds while idle.
A local baseline excludes historical files on the initial launch, and reviewed
paths persist across restarts. New recordings during downtime are detected at
the next scan. Historical files may be reviewed explicitly with
`uploader.py --review-file <absolute path in Captures>` or
`uploader.py --recover`. A Windows mutex prevents duplicate uploader instances.

Configure the Windows scheduled task to start at logon and repeat every five
minutes, run only while the user is logged in, ignore new instances while
running, allow startup and continued execution on battery power, and restart on
failure. The existing task can be retained if a separate user-level recovery
task is necessary because the old task requires administrator privileges.

All new uploads declare `selfDeclaredMadeForKids: false`; use this only for
videos genuinely not directed at children.

GitHub commits do not deploy the local Windows application automatically.
Keep OAuth tokens, pending jobs, upload journals and other private runtime
data out of the repository.
