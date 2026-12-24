# Cloud GPU for Worlds

Open **Worlds → Cloud GPU**. The local render buttons still use the original pipeline. Cloud GPU is optional and applies to Worlds jobs. Studio cannot buy, start or terminate instances. The provider controls the bill.

## Compare prices before renting

**Check prices** requests public listings from [Vast.ai](https://cloud.vast.ai/create/) and [Shadeform](https://platform.shadeform.ai/). Studio caches the results locally for up to two minutes. Opening the dialog makes no supplier requests. Offline mode disables price and connection checks.

* Filter by minimum VRAM and maximum USD/hour. Vast results require a single available, verified, non-bid offer with CUDA and a direct port. Shadeform results require a single NVIDIA GPU with an available on-demand region. The displayed list only covers returned offers. Some hosts, images and regions may lack usable SSH or Blender support.
* **Rent** opens the supplier's marketplace. Find the matching offer and verify the GPU, memory, host, price, disk and network costs before checkout. [Runpod](https://console.runpod.io/deploy) is also linked for manual comparison. **Use rate** only copies the number into the estimate.
* Compare the same representative frame or short angle on machines you already have access to. Enter each measured seconds/frame in its row and sort by **Estimated total**. The full timeline estimate is hourly rate × seconds/frame × timeline frames ÷ 3,600. A cheaper hourly machine may cost more per completed frame. Startup and upload overhead can dominate a one-frame test. The estimate excludes provider fees and idle time. Enter the actual rate before uploading.
* For free community rendering, **Build local .blend** submits a local Blender export. Download it from the queue and check [SheepIt](https://www.sheepit-renderfarm.com/) project limits, Blender versions, points and queue availability before submitting manually. Volunteer computers can receive the scene. Only use non-confidential projects with appropriate redistribution rights. There is no guaranteed GPU or deadline.

## Connect a rented machine or your own workstation

1. Keep CineForge on localhost with local Blender 4.5 LTS, FFmpeg and an OpenSSH client. Use a trusted Linux worker with enough disk and GPU memory, an NVIDIA driver, Python 3 and Blender 4.5 LTS available as `blender` on the noninteractive SSH path. Choose a direct SSH endpoint that supports remote commands, binary transfers and public-key login. Shell-only web consoles do not work.
2. Register your **public** key with your supplier. Keep your private key on the Studio machine. Set up a dedicated alias in `~/.ssh/config` (Windows OpenSSH uses `%USERPROFILE%\.ssh\config`). Replace the example values with the dashboard details.

   ```sshconfig
   Host cineforge-gpu
     HostName host.example.com
     Port 22
     User ubuntu
     IdentityFile ~/.ssh/id_ed25519
     IdentitiesOnly yes
   ```

3. Verify the server fingerprint through an independent trusted provider channel before accepting it. Run `ssh cineforge-gpu 'python3 --version && blender -b --disable-autoexec --version'`. Use a local SSH agent for a passphrase-protected key. The Studio process must be able to connect without a password prompt. To choose a different alias set `CINEFORGE_GPU_HOST` before launching Studio. Recheck the fingerprint when replacing a rental.
4. With a world and plan ready, turn off offline mode and choose **Test connection**. This runs a fixed worker through SSH and checks Cycles for OptiX or CUDA. No project is sent during the check. A successful check establishes device discovery, not render capacity.
5. Select an image or video output, enter a rate (zero for your own free worker) and timeout, and start with **Test current frame**. Review the destination and approve sending the scene. Use only trusted, self-contained worlds. The remote machine receives the full compiled Blender file including packed assets, even for a single frame. Ensure you can legally share it. External linked files and add-ons are not synchronized.
6. Check the result, per-frame timing and GPU log before submitting a whole angle or timeline. **Stop or destroy the instance at the provider after use and check for remaining storage charges.** Cancel, timeout, closing Studio and SSH disconnects do not end billing. Set provider-side spending limits or automatic shutdown where available.

## Transfer and recovery

Studio prepares the editable shot locally with Blender in the background. Direct SSH uses the configured host, strict known-host checks and disabled agent forwarding. The worker uses a temporary directory, disables Blender script auto-execution and requests Cycles GPU rendering. A missing supported device blocks the job. CineForge does not retain supplier account keys or install a remote service. A third-party host can access the scene, and temporary cleanup cannot guarantee deletion by that provider.

Each batch of up to 480 outstanding frames transfers the packed file. Keep the local machine awake and connected. Frames return with individual SHA-256 checksums. The existing local validation and FFmpeg stages handle the result. The timeout applies across batches per attempt, starting after local preparation. The queue reports the latest successful transfer and render time, not a cumulative invoice. After a failure or restart, verify the host and billing before **Resume**. This confirms a new transfer and timeout while retaining validated frames. A changed worker identity or source revision can require a fresh job.
