========================================================================

Takeout Date Restorer Instruction Manual (README)

This portable tool automatically decompresses, merges, and restores the
original timestamps of multiple ZIP files exported via Google Takeout,
completely locally without needing any installation.
*This tool is specifically optimized for Google Photos ZIP archives.

👉 Detailed Instruction Manual with Images (Web Version):
https://www.zumentools.com/photos_restorer_guide.html

■ 1. Package Contents

Please verify that the following files are inside the decompressed folder:

[python-3.11.x-embed-amd64] -- Portable Python Environment (Do not touch)

1_Put_ZIPs_Here             -- Folder to place Takeout ZIP files to process

2_Restored_Photos           -- Output folder where restored files are saved

Start_Tool.bat              -- Double-click to start the tool

takeout_date_restorer.py    -- Python restorer core program (Takeout Date Restorer)

README_JA.txt               -- Instruction manual (Japanese version)

README_EN.txt               -- This instruction manual (English version)

■ 2. Easy Steps

[Step 1: Place ZIP Files]

Right-click the downloaded ZIP file and extract it completely.

Copy all the downloaded ZIP files from Google Takeout into the "1_Put_ZIPs_Here" folder.
*Ensure that all ZIP files are completely downloaded to your local storage first (hard drive, external SSD, etc.).

[Step 2: Run Process]

Double-click "Start_Tool.bat" to launch the process.

The process runs fully automatically: extracting, restoring, and cleaning up
one ZIP file at a time to preserve drive space. Progress is shown in JA/EN.

Once "All processes completed successfully!" is displayed, you can close the window.

Open the "2_Restored_Photos" folder to access your organized files.

Date_Restored -- Timestamps restored successfully

Date_Missing  -- No date info found in metadata or internal headers

After completion, a detailed text log 3_Restoration_Log_YYYYMMDDHHMM.txt (e.g., 2_Restored_Photos/3_Restoration_Log_202606171446.txt) will be automatically created
inside the "2_Restored_Photos" folder. You can check which files were restored and what dates
were applied anytime.

■ 3. Disclaimer (Please read carefully / Data Backup Request)

While this tool is carefully designed with safety in mind, unexpected errors can occur. Please make sure to back up all your source ZIP files and original photo/video data to another drive or external storage before running the process.

The creator and distributor of this tool shall not be liable for any direct, indirect, incidental, or consequential damages, including but not limited to loss of data, corrupted files, hardware failure, or other damages arising from the use of or inability to use this tool. Please use it at your own risk.

■ 4. Frequently Asked Questions (Q&A)

Q1. "Windows protected your PC" popup appears upon launching.
A1. This is a default warning from Windows SmartScreen for unknown batch files.
Click "More info" and select "Run anyway" to start the process safely.
The tool runs completely offline and does not perform any suspicious network activity.

Q2. Why are some files sorted into the "Date_Missing" folder?
A2. Screenshots, images saved from SNS/messaging apps like LINE/WhatsApp often
do not possess any Exif data (original date) from the beginning.
Also, metadata (JSON) might be missing due to Google Takeout specifications.
Files with absolutely no timestamp data are saved into the "Date_Missing"
folder without any modification to prevent them from being lost.

Q3. "No space left on device" error appeared. How much free space do I need?
A3. While this tool is space-optimized, you temporarily need enough space
on the drive where this tool folder is located to decompress the largest
single ZIP file in your queue.

Approximate temporary free space needed per ZIP based on split size:
* 1 GB Splits -- Approx. 1.5 GB - 2.0 GB of free space.
* 2 GB Splits -- Approx. 3.0 GB - 4.0 GB of free space.
* 4 GB Splits -- Approx. 6.0 GB - 8.0 GB of free space.
* 10 GB Splits -- Approx. 15.0 GB - 20.0 GB of free space.
* 50 GB Splits -- Approx. 70.0 GB - 80.0 GB of free space.

*Note: In addition to the temp space, you also need enough space on the 
same drive to save the finalized "2_Restored_Photos" folder.
If space is insufficient, please move the entire tool folder to another 
drive with plenty of free space (e.g., external HDD) and run it again.


Q4. Is there any leftover trash if I force close the window during the process?
A4. If you close the window midway, the temporary "temp_work_area" might
remain on your drive, consuming storage.
However, running "Start_Tool.bat" again will automatically detect and
completely clean up the previous temporary folder before starting.
The log file is generated with a unique timestamp inside the "2_Restored_Photos" folder every time you run the
tool, so previous logs will not be overwritten or lost.

■ 5. Support the Developer

If this tool saved your memories and helped you, please consider buying
me a coffee! Your support keeps me motivated to fix bugs and build tools.

Buy Me a Coffee: https://www.buymeacoffee.com/your-username

========================================================================