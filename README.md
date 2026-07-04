# **📸 Takeout Date Restorer (Google Photos Timestamp Fixer)**

[🇯🇵 日本語 (Japanese)](#bookmark=id.bf42s8kn0b0m) | [🇺🇸 English](#bookmark=id.7s9920ni1w74)

## **🇯🇵 Japanese (日本語)**

**Google Takeoutでダウンロードした写真や動画の日付が「今日の日付」になってしまう問題を解決する、完全ローカル環境対応の全自動・日時復元ツールです。**

Googleフォトからエクスポートした分割ZIPファイルを**解凍せずに**そのまま配置するだけで、JSONメタデータおよび写真のExif情報を解析し、正しい撮影日時を全自動で完全復元します。

👉 [**画像付きの詳しい使い方マニュアル（Web版）はこちら**](https://www.zumentools.com/photos_restorer_guide.html)

### **✨ 主な機能 (Features)**

* **完全ローカル処理**: 外部サーバーとの通信は一切行いません。プライベートな写真が外部に漏れる心配はありません。
* **省メモリ＆大容量対応**: ZIPファイルを1つずつストリーミングで解凍・処理・クリーンアップするため、50GB以上の大容量データでもPCのメモリやディスクを無駄に圧迫しません。
* **クロスZIPフラグメンテーション対応**: 写真本体とメタデータ(JSON)が別々のZIPファイルに分断されてしまうGoogle側の仕様(バグ)に対応。事前に全ZIPを横断スキャンして「マスターJSONデータベース」を構築します。
* **強力なファジーマッチング**: 文字数制限による名前の切り捨てや、サフィックスの文字化け（.supplemental-metadata 等）を逆算し、JSONファイルとメディアファイルを正確に紐付けます。

### **🚀 使い方 (一般ユーザー向け)**

プログラミングの知識やインストールは一切不要です。

1. 緑色の Code ボタン ＞ Download ZIP から本ツール一式をダウンロードし、解凍します。
2. Google Takeoutで取得した分割ZIPファイル群（takeout-001.zip等）を、**絶対に解凍せずにそのまま** 1\_Put\_ZIPs\_Here フォルダに入れます。
3. Start\_Tool.bat をダブルクリックして実行します。
4. 処理が完了すると、2\_Restored\_Photos フォルダ内に日時が復元された写真が自動保存されます。

### **💻 使い方 (開発者向け / Python環境がある場合)**

git clone \[https://github.com/0202takumi/Takeout-Date-Restorer.git](https://github.com/0202takumi/Takeout-Date-Restorer.git)  
cd Takeout-Date-Restorer  
# 1\_Put\_ZIPs\_Here に対象のZIPファイルを配置  
python takeout\_date\_restorer.py

### **⚠️ 免責事項**

本ツールは安全性に最大限配慮して設計されていますが、不測のエラーに備え、必ず**元のZIPファイルおよび写真データのバックアップ**を別のドライブに保管した上で、自己責任において実行してください。

### **☕ 開発者を支援する**

もしこのツールがあなたの大切な思い出の復元に役立ちましたら、今後のメンテナンスや開発継続のため、温かいコーヒーを1杯ごちそうしていただけると大変励みになります！

## **🇺🇸 English**

**A fully local, automated timestamp restoration tool that fixes the issue where photos/videos downloaded via Google Takeout lose their original dates and change to "today's date".**

Simply place your exported split ZIP files from Google Photos **without extracting them**. The tool will automatically parse the JSON metadata and Exif info to completely restore the original shooting timestamps.

👉 [**Detailed Instruction Manual with Images (Web Version)**](https://www.zumentools.com/photos_restorer_guide.html)

### **✨ Key Features**

* **100% Local Processing**: No external server communication. Your privacy is fully protected.
* **Memory Efficient \& Large Scale Ready**: Processes ZIP files one by one using a streaming extraction method. It can handle 50GB+ of data without causing Out-of-Memory crashes.
* **Cross-ZIP Fragmentation Rescue**: Solves Google's bug where a photo and its metadata (JSON) are split into completely different ZIP files by building a Master JSON Database pre-scan.
* **Advanced Fuzzy Matching**: Accurately links JSON files to media files by reverse-engineering Google's filename truncation and suffix corruption bugs.

### **🚀 How to Use (Portable Version for General Users)**

No programming knowledge or installation is required.

1. Download the tool by clicking the green Code button > Download ZIP and extract it.
2. Place your downloaded Google Takeout ZIP files (e.g., takeout-001.zip) into the 1\_Put\_ZIPs\_Here folder **as they are (do NOT extract them)**.
3. Double-click Start\_Tool.bat to run the process.
4. Once completed, your restored photos will be saved in the 2\_Restored\_Photos folder.

### **💻 How to Use (For Developers / Python Users)**

git clone \[https://github.com/0202takumi/Takeout-Date-Restorer.git](https://github.com/0202takumi/Takeout-Date-Restorer.git)  
cd Takeout-Date-Restorer  
# Place your target ZIP files in '1\_Put\_ZIPs\_Here'  
python takeout\_date\_restorer.py

### **⚠️ Disclaimer**

While this tool is designed with maximum safety in mind, please **ALWAYS back up your original ZIP files and photo data** to another drive before running the process. Use at your own risk.

### **☕ Support the Developer**

If this tool helped save your precious memories, consider buying me a coffee! Your support keeps me motivated to fix bugs and build more tools.

