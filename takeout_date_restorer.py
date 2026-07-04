# -*- coding: utf-8 -*-
import os
import sys
import json
import zipfile
import shutil
import datetime
import platform
import re
import unicodedata
from pathlib import Path

# ==========================================
# フォルダパスの設定 (完全英語名に統一)
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_ZIP_DIR = os.path.join(BASE_DIR, "1_Put_ZIPs_Here")
OUTPUT_DIR = os.path.join(BASE_DIR, "2_Restored_Photos")
TEMP_EXTRACT_DIR = os.path.join(BASE_DIR, "temp_work_area")

EXCLUDE_FILENAMES = {'.ds_store', 'thumbs.db', 'metadata.json'} # supplemental...は後で処理するため除外しない

# ==========================================
# Windows用の超ロングパス対応
# ==========================================
def get_long_path(path):
    if not path:
        return path
    abs_path = os.path.abspath(path)
    if platform.system() == "Windows":
        if not abs_path.startswith("\\\\?\\"):
            if abs_path.startswith("\\\\"):
                return "\\\\?\\UNC\\" + abs_path[2:]
            return "\\\\?\\" + abs_path
    return abs_path

def robust_makedirs(path):
    os.makedirs(get_long_path(path), exist_ok=True)

def robust_exists(path):
    return os.path.exists(get_long_path(path))

def robust_utime(path, timestamp):
    try:
        os.utime(get_long_path(path), (timestamp, timestamp))
    except Exception:
        pass

def robust_rmtree(path):
    long_path = get_long_path(path)
    if not os.path.exists(long_path):
        return
        
    for root, dirs, files in os.walk(long_path, topdown=False):
        for name in files:
            file_path = os.path.join(root, name)
            long_file_path = get_long_path(file_path)
            try:
                os.chmod(long_file_path, 0o777)
                os.remove(long_file_path)
            except Exception:
                pass
        for name in dirs:
            dir_path = os.path.join(root, name)
            long_dir_path = get_long_path(dir_path)
            try:
                os.chmod(long_dir_path, 0o777)
                os.rmdir(long_dir_path)
            except Exception:
                pass
    try:
        os.chmod(long_path, 0o777)
        os.rmdir(long_path)
    except Exception:
        pass

def get_unique_dest_path(base_dir, filename):
    name, ext = os.path.splitext(filename)
    dest_path = os.path.join(base_dir, filename)
    counter = 1
    while robust_exists(dest_path):
        dest_path = os.path.join(base_dir, f"{name}_{counter}{ext}")
        counter += 1
    return dest_path

def get_relative_path_under_google_photos(full_path, temp_dir):
    rel_path = os.path.relpath(full_path, temp_dir)
    parts = Path(rel_path).parts
    
    target_folders = ["Google フォト", "Google Photos"]
    for i, part in enumerate(parts):
        if part in target_folders:
            if i + 1 < len(parts):
                return os.path.join(*parts[i+1:])
                
    if len(parts) > 1 and parts[0] == "Takeout":
        if len(parts) > 2:
            return os.path.join(*parts[2:])
        return parts[-1]
        
    return rel_path

def check_free_space(folder):
    try:
        total, used, free = shutil.disk_usage(get_long_path(folder))
        free_gb = free / (1024 ** 3)
        return free_gb
    except Exception:
        return 999.0

# ==========================================
# 文字列の正規化 (Mac/iOSの濁点分離問題等を解決)
# ==========================================
def normalize_str(s):
    if not s: return ""
    return unicodedata.normalize('NFC', str(s)).lower()

def get_normalized_dir_key(filepath):
    # ZIP内部パスやローカル絶対パスから、「Google フォト/」以下のフォルダ階層を抽出し、正規化する
    path_str = str(filepath).replace('\\', '/')
    parts = path_str.split('/')
    
    target_folders = ["google フォト", "google photos"]
    for i, part in enumerate(parts):
        if part.lower() in target_folders:
            if i + 1 < len(parts):
                return normalize_str('/'.join(parts[i+1:-1]))
                
    if len(parts) > 1 and parts[0].lower() == "takeout":
        if len(parts) > 2:
            return normalize_str('/'.join(parts[2:-1]))
            
    if len(parts) > 1:
        return normalize_str('/'.join(parts[:-1]))
    return "root"

# ==========================================
# 撮影日時抽出エンジン (アドバンスドJSONマッチング対応)
# ==========================================
def parse_date_string(date_str, fmt):
    try:
        dt = datetime.datetime.strptime(date_str, fmt)
        return dt.timestamp()
    except Exception:
        return None

def parse_iso_string(date_str):
    try:
        clean_str = date_str.replace('T', ' ')
        if clean_str.endswith('Z'):
            clean_str = clean_str[:-1]
        clean_str = re.split(r'[\+\-]\d{2}', clean_str)[0].strip()
        
        if '.' in clean_str:
            clean_str = clean_str.split('.')[0]
            
        for fmt in ('%Y-%m-%d %H:%M:%S', '%Y/%m/%d %H:%M:%S', '%Y%m%d%H%M%S'):
            ts = parse_date_string(clean_str, fmt)
            if ts:
                return ts
    except Exception:
        pass
    return None

def parse_mp4_mov_time_headers(buffer):
    box_types = [b'mvhd', b'tkhd', b'mdhd']
    for box in box_types:
        idx = buffer.find(box)
        if idx != -1 and idx + 16 <= len(buffer):
            version = buffer[idx + 4]
            if version == 0 and idx + 12 <= len(buffer):
                creation_bytes = buffer[idx + 8 : idx + 12]
                creation_seconds = int.from_bytes(creation_bytes, byteorder='big')
                if creation_seconds > 0:
                    epoch_timestamp = creation_seconds - 2082844800
                    if 315532800 < epoch_timestamp < 2524608000:
                        return epoch_timestamp
            elif version == 1 and idx + 20 <= len(buffer):
                creation_bytes = buffer[idx + 12 : idx + 20]
                creation_seconds = int.from_bytes(creation_bytes, byteorder='big')
                if creation_seconds > 0:
                    epoch_timestamp = creation_seconds - 2082844800
                    if 315532800 < epoch_timestamp < 2524608000:
                        return epoch_timestamp
    return None

def get_exif_date_fallback(filepath):
    try:
        filepath_long = get_long_path(filepath)
        file_size = os.path.getsize(filepath_long)
        
        with open(filepath_long, 'rb') as f:
            buffer_start = f.read(1024 * 1024)
            buffer_end = b''
            if file_size > 1024 * 1024:
                try:
                    f.seek(-1024 * 1024, os.SEEK_END)
                    buffer_end = f.read(1024 * 1024)
                except Exception:
                    pass
                    
        buffer = buffer_start + buffer_end
        if not buffer:
            return None

        video_time = parse_mp4_mov_time_headers(buffer)
        if video_time:
            return video_time

        pattern_exif = b'(19[8-9]\d|20[0-5]\d):(0[1-9]|1[0-2]):(0[1-9]|[12]\d|3[01]) (0\d|1\d|2[0-3]):([0-5]\d):([0-5]\d)'
        match = re.search(pattern_exif, buffer)
        if match:
            date_str = match.group(0).decode('ascii', errors='ignore')
            ts = parse_date_string(date_str, '%Y:%m:%d %H:%M:%S')
            if ts:
                return ts

        pattern_iso = b'(19[8-9]\d|20[0-5]\d)-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])[T ](0\d|1\d|2[0-3]):([0-5]\d):([0-5]\d)([\.\d]+)?(Z|[\+\-]\d{2}:?\d{2})?'
        match = re.search(pattern_iso, buffer)
        if match:
            date_str = match.group(0).decode('ascii', errors='ignore')
            ts = parse_iso_string(date_str)
            if ts:
                return ts
                
    except Exception:
        pass
    return None

# ==========================================
# 究極のファジーマッチングアルゴリズム
# ==========================================
def get_fuzzy_keys_by_priority(filename):
    # ファイル名から優先度順（6段階）にマッチングキーのリストを生成する
    name = normalize_str(filename)
    name_no_ext = normalize_str(os.path.splitext(filename)[0])
    
    # Priority 0: 完全一致
    p0 = {name, name_no_ext}
    
    # Priority 1: Takeoutによる文字数切り捨て対策
    p1 = set()
    for s in [name, name_no_ext]:
        if len(s) > 35:
            p1.update([s[:35], s[:40], s[:46], s[:47], s[:50]])
            
    # Priority 2: 修飾子除去 (編集済み、(1) など)
    p2 = set()
    clean1 = re.sub(r'\(\d+\)$', '', name_no_ext).strip()
    clean2 = re.sub(r'[-_]?(編集済み|edited|エクスポート)$', '', clean1).strip()
    clean3 = re.sub(r'\(\d+\)$', '', clean2).strip()
    clean4 = re.sub(r'のコピー$', '', clean3).strip()
    p2.update([normalize_str(c) for c in [clean1, clean2, clean3, clean4]])
    
    # Priority 3: 拡張子の後の連番バグ除去
    p3 = set()
    match = re.search(r'(.*)\.[a-z0-9]{2,4}\(\d+\)$', name)
    if match:
        base = match.group(1)
        p3.update([normalize_str(base), normalize_str(re.sub(r'\(\d+\)$', '', base).strip())])
        
    # Priority 4: 前半の共通部分
    p4 = set()
    if len(clean4) > 15:
        p4.update([normalize_str(clean4[:15]), normalize_str(clean4[:20])])
        
    # Priority 5: 数字シグネチャ (日付・時刻部分のみを抽出した最後の砦)
    p5 = set()
    digits = re.sub(r'\D', '', clean4)
    if len(digits) >= 8:
        p5.add(digits)
        
    # 優先度ごとの重複排除
    p1 = p1 - p0
    p2 = p2 - p0 - p1
    p3 = p3 - p0 - p1 - p2
    p4 = p4 - p0 - p1 - p2 - p3
    p5 = p5 - p0 - p1 - p2 - p3 - p4
    
    return [list(p0), list(p1), list(p2), list(p3), list(p4), list(p5)]

def clean_filename_for_match(filename):
    name_without_ext = os.path.splitext(filename)[0]
    name_clean = re.sub(r'\(編集済み\)$', '', name_without_ext)
    name_clean = re.sub(r'-編集済み$', '', name_clean)
    name_clean = re.sub(r'\(edited\)$', '', name_clean)
    name_clean = re.sub(r'-edited$', '', name_clean)
    name_clean = re.sub(r'\(\d+\)$', '', name_clean)
    return name_clean.strip().lower()

def extract_base_name(filename):
    # ファイル名から最もコアとなるベース名（拡張子や余計なサフィックスを削除したもの）を抽出する
    # 例: "IMG_1234(1).jpg" -> "img_1234"
    #     "2023-01-01-120000.mp4" -> "2023-01-01-120000"
    clean_name = clean_filename_for_match(filename)
    # さらに、連番らしきもの (-1, _1 など) を削除してみる
    base_name = re.sub(r'[-_]\d+$', '', clean_name)
    return base_name

# ==========================================
# 【新開発】全ZIP横断・事前マスターJSONデータベース構築
# ==========================================
def build_master_json_database(target_zips, details_log):
    print("\n🔍 [事前準備 / Preparation] すべてのZIPを横断スキャンして『マスターJSONデータベース』を構築中... / Building Master JSON Database across all ZIPs...")
    print("   (この処理により、別々のZIPに分断されたJSONと画像も完璧に結合されます / This perfectly links JSON and media files split across different ZIPs)")
    
    master_db_by_dir = {}
    master_db_global = [{} for _ in range(6)]
    total_json_parsed = 0

    def register_to_db(dir_key, filename_for_keys, timestamp_sec):
        if dir_key not in master_db_by_dir:
            master_db_by_dir[dir_key] = [{} for _ in range(6)]
            
        priorities = get_fuzzy_keys_by_priority(filename_for_keys)
        for p_idx, p_keys in enumerate(priorities):
            for k in p_keys:
                if k not in master_db_by_dir[dir_key][p_idx]:
                    master_db_by_dir[dir_key][p_idx][k] = timestamp_sec
                if k not in master_db_global[p_idx]:
                    master_db_global[p_idx][k] = timestamp_sec

    for zip_path in target_zips:
        try:
            with zipfile.ZipFile(get_long_path(zip_path), 'r') as zip_ref:
                for info in zip_ref.infolist():
                    if info.is_dir(): continue
                    filename_lower = info.filename.lower()
                    
                    if filename_lower in EXCLUDE_FILENAMES: continue
                    # 今回の最強処理：JSONのみをメモリ上で直接読み込んで解析する
                    if not filename_lower.endswith('.json'): continue
                    
                    try:
                        json_bytes = zip_ref.read(info)
                        metadata = json.loads(json_bytes.decode('utf-8', errors='ignore'))
                        
                        title = metadata.get("title", "")
                        timestamp_sec = None
                        
                        time_data = metadata.get("photoTakenTime", {})
                        if isinstance(time_data, dict) and time_data.get("timestamp"):
                            timestamp_sec = float(time_data.get("timestamp"))
                        elif isinstance(metadata.get("creationTime"), dict) and metadata["creationTime"].get("timestamp"):
                            timestamp_sec = float(metadata["creationTime"]["timestamp"])
                            
                        if not timestamp_sec: continue
                        
                        dir_key = get_normalized_dir_key(info.filename)
                        json_filename = os.path.basename(info.filename)
                        
                        if title:
                            register_to_db(dir_key, title, timestamp_sec)
                            
                        json_base_name = os.path.splitext(json_filename)[0]
                        json_base_name = re.sub(r'\.supplemental.*$', '', json_base_name, flags=re.IGNORECASE)
                        register_to_db(dir_key, json_base_name, timestamp_sec)
                        
                        total_json_parsed += 1
                    except:
                        pass
        except Exception as e:
            print(f"⚠️ {os.path.basename(zip_path)} の事前スキャン中にエラー / Pre-scan error: {e}")
            
    print(f"✅ マスターJSONデータベース構築完了！ / Master JSON Database built! (有効なJSON総数 / Valid JSONs: {total_json_parsed})\n")
    return master_db_by_dir, master_db_global

def process_single_zip(zip_path, completed_base, failed_base, details_log, master_db_by_dir, master_db_global):
    zip_name = os.path.basename(zip_path)
    print(f"--------------------------------------------------")
    print(f"📦 [メディア処理開始 / Media Processing Start] {zip_name}")
    print(f"--------------------------------------------------")
    details_log.append(f"=== Archive Start: {zip_name} ===\n")
    
    temp_work_path = get_long_path(TEMP_EXTRACT_DIR)
    if os.path.exists(temp_work_path):
        robust_rmtree(TEMP_EXTRACT_DIR)
    robust_makedirs(TEMP_EXTRACT_DIR)
    
    print(f"⏳ [1/3] ZIPを解凍中... (大容量ファイルは数分かかる場合があります)\n       Extracting ZIP... (This may take several minutes for large files)")
    try:
        with zipfile.ZipFile(get_long_path(zip_path), 'r') as zip_ref:
            for member in zip_ref.infolist():
                if member.is_dir():
                    robust_makedirs(os.path.join(TEMP_EXTRACT_DIR, member.filename))
                    continue
                    
                extracted_path = os.path.join(TEMP_EXTRACT_DIR, member.filename)
                robust_makedirs(os.path.dirname(extracted_path))
                
                temp_file_path = extracted_path + ".tmp"
                success_write = False
                try:
                    with zip_ref.open(member) as source, open(get_long_path(temp_file_path), "wb") as target:
                        shutil.copyfileobj(source, target)
                    success_write = True
                except Exception as write_err:
                    try:
                        if os.path.exists(get_long_path(temp_file_path)):
                            os.remove(get_long_path(temp_file_path))
                    except: pass
                    details_log.append(f"[ERR_WRITE] Failed to decompress {member.filename} (Error: {str(write_err)})\n")
                    print(f"🚨 解凍書き込みエラー (容量不足の可能性) / Write error during extraction (possible out of disk space): {os.path.basename(member.filename)}")
                
                if success_write:
                    try:
                        if os.path.exists(get_long_path(extracted_path)):
                            os.remove(get_long_path(extracted_path))
                        os.rename(get_long_path(temp_file_path), get_long_path(extracted_path))
                    except Exception as rename_err:
                        details_log.append(f"[ERR_RENAME] Failed to rename {member.filename} (Error: {str(rename_err)})\n")
                        
    except Exception as e:
        print(f"❌ エラー: {zip_name} の展開中に致命的な問題が発生しました。 / Extraction failed: {str(e)}")
        details_log.append(f"[CRITICAL_ZIP_ERR] Decompression failed for {zip_name}: {str(e)}\n")
        return 0, 0, 0, 1

    all_media_files = []
    
    for root, _, filenames in os.walk(get_long_path(TEMP_EXTRACT_DIR)):
        for filename in filenames:
            filename_lower = filename.lower()
            
            if filename_lower in EXCLUDE_FILENAMES: continue
            if filename_lower == 'metadata.json': continue
            
            # JSONは事前横断スキャンで全情報取得済みのため、メディアファイルとして抽出しない
            if filename_lower.endswith('.json'): continue
                
            clean_root = root
            if root.startswith("\\\\?\\"):
                clean_root = root[4:]
                
            full_path = os.path.join(clean_root, filename)
            all_media_files.append(full_path)

    total_media = len(all_media_files)
    print(f"🔍 展開されたメディアファイル / Extracted media files: {total_media}")

    if total_media == 0:
        robust_rmtree(TEMP_EXTRACT_DIR)
        details_log.append(f"[INFO] No processable media files in {zip_name}.\n")
        return 0, 0, 0, 0

    print("⏳ [2/3] 日時修復と保存先への移動を実行中... / Restoring timestamps and organizing files...")
    
    json_success_count = 0
    exif_success_count = 0
    failed_count = 0
    local_err_count = 0

    for idx, m_path in enumerate(all_media_files):
        try:
            rel_path_under_photos = get_relative_path_under_google_photos(m_path, TEMP_EXTRACT_DIR)
            rel_dir = os.path.dirname(rel_path_under_photos)
            filename = os.path.basename(rel_path_under_photos)
            
            # マスターDBとの照合用キーを生成
            dir_key = get_normalized_dir_key(m_path)
            media_priorities = get_fuzzy_keys_by_priority(filename)
            
            timestamp_sec = None
            matched_by_json = False
            matched_by_exif = False
            
            # ========================================================
            # 【第1段階：マスターDB (ディレクトリ指定) での完全ルックアップ】
            # ========================================================
            if dir_key in master_db_by_dir and not matched_by_json:
                db_local = master_db_by_dir[dir_key]
                for p_idx, p_keys in enumerate(media_priorities):
                    for k in p_keys:
                        if k in db_local[p_idx]:
                            timestamp_sec = db_local[p_idx][k]
                            matched_by_json = True
                            break
                    if matched_by_json: break
            
            # ========================================================
            # 【第2段階：マスターDB (全ディレクトリ横断) での究極ルックアップ】
            # (クロスZIPフラグメンテーションの救済)
            # ========================================================
            if not matched_by_json:
                for p_idx, p_keys in enumerate(media_priorities):
                    for k in p_keys:
                        if k in master_db_global[p_idx]:
                            timestamp_sec = master_db_global[p_idx][k]
                            matched_by_json = True
                            break
                    if matched_by_json: break

            # ========================================================
            # 【第3段階：Exif/動画内部ヘッダーの救済スキャン】
            # ========================================================
            if not matched_by_json:
                exif_timestamp = get_exif_date_fallback(m_path)
                if exif_timestamp:
                    timestamp_sec = exif_timestamp
                    matched_by_exif = True
            
            # 【書き込み・仕分け移動処理】
            if (matched_by_json or matched_by_exif) and timestamp_sec:
                robust_utime(m_path, timestamp_sec)
                
                dest_dir = os.path.join(completed_base, rel_dir)
                robust_makedirs(dest_dir)
                dest_file_path = get_unique_dest_path(dest_dir, filename)
                
                dt_str = datetime.datetime.fromtimestamp(timestamp_sec).strftime('%Y-%m-%d %H:%M:%S')
                
                try:
                    shutil.move(get_long_path(m_path), get_long_path(dest_file_path))
                    robust_utime(dest_file_path, timestamp_sec)
                except Exception:
                    shutil.copy2(get_long_path(m_path), get_long_path(dest_file_path))
                    robust_utime(dest_file_path, timestamp_sec)
                
                if matched_by_json:
                    json_success_count += 1
                    details_log.append(f"[RESTORED_BY_JSON] {filename} -> {dt_str}\n")
                else:
                    exif_success_count += 1
                    details_log.append(f"[RESTORED_BY_EXIF] {filename} -> {dt_str}\n")
            else:
                dest_dir = os.path.join(failed_base, rel_dir)
                robust_makedirs(dest_dir)
                dest_file_path = get_unique_dest_path(dest_dir, filename)
                
                try:
                    shutil.move(get_long_path(m_path), get_long_path(dest_file_path))
                except Exception:
                    shutil.copy2(get_long_path(m_path), get_long_path(dest_file_path))
                    
                failed_count += 1
                details_log.append(f"[FAILED_NO_DATE] {filename} (No metadata found)\n")
            
            if idx > 0 and idx % 300 == 0:
                print(f" └─ 仕分け中 / Organizing: {idx}/{total_media} ...")
                
        except Exception as e:
            local_err_count += 1
            err_msg = f"[FILE_ERR] File: {os.path.basename(m_path)}\nError: {str(e)}\n"
            details_log.append(err_msg + "\n")
            print(f"🚨 ファイル処理エラー (容量不足やファイルロックの可能性) / File processing error (possible disk full or file lock): {os.path.basename(m_path)}")
            
            try:
                err_dest_dir = os.path.join(failed_base, "Unknown_Error")
                robust_makedirs(err_dest_dir)
                err_dest_file_path = get_unique_dest_path(err_dest_dir, os.path.basename(m_path))
                shutil.move(get_long_path(m_path), get_long_path(err_dest_file_path))
            except Exception:
                pass

    print(f"⏳ [3/3] 一時解凍ファイルを完全にクリーンアップ中... / Cleaning up temporary workspace...")
    robust_rmtree(TEMP_EXTRACT_DIR)
    
    success_total = json_success_count + exif_success_count
    print(f"✅ 『{zip_name}』処理完了! / Processing completed! (成功/Success: {success_total} [JSON:{json_success_count} / Exif:{exif_success_count}], 日付なし/No Date: {failed_count}, 失敗エラー/Errors: {local_err_count})")
    details_log.append(f"=== Archive End: {zip_name} (JSON_Success: {json_success_count}, Exif_Success: {exif_success_count}, No_Date: {failed_count}, Error: {local_err_count}) ===\n\n")
    return json_success_count, exif_success_count, failed_count, local_err_count

def process_photos():
    print("==================================================")
    print("📸 Takeout Date Restorer")
    print("==================================================")
    
    robust_makedirs(INPUT_ZIP_DIR)
    robust_makedirs(OUTPUT_DIR)
    
    temp_work_path = get_long_path(TEMP_EXTRACT_DIR)
    if os.path.exists(temp_work_path):
        print("🧹 前回の一時ファイルを自動消去しています... / Cleaning previous temp files...")
        robust_rmtree(TEMP_EXTRACT_DIR)
    robust_makedirs(TEMP_EXTRACT_DIR)

    target_zips = []
    try:
        for f in os.listdir(get_long_path(INPUT_ZIP_DIR)):
            if f.lower().endswith('.zip'):
                target_zips.append(os.path.join(INPUT_ZIP_DIR, f))
    except Exception as e:
        print(f"❌ エラー: フォルダの読み込みに失敗しました / Folder access failed: {str(e)}")
        return
    
    if not target_zips:
        print(f"\n❌ エラー: 対象のZIPファイルが見つかりません。 / ERROR: ZIP files not found.")
        print(f"   『{os.path.basename(INPUT_ZIP_DIR)}』フォルダの中に、ZIPファイルをすべて入れてから再度起動してください。\n   Please put your ZIP files into the folder \"{os.path.basename(INPUT_ZIP_DIR)}\" and run again.")
        return

    target_zips.sort()

    print(f"\n📦 {len(target_zips)} 個のZIPファイルを検出しました。 / Found {len(target_zips)} ZIP files.")
    for tz in target_zips:
        size_mb = os.path.getsize(get_long_path(tz)) / (1024 * 1024)
        print(f"  ├─ {os.path.basename(tz)} ({size_mb:.1f} MB)")
    print()

    free_gb = check_free_space(BASE_DIR)
    print(f"📊 ドライブの空き容量 / Free space: {free_gb:.1f} GB")
    print("--------------------------------------------------")

    start_time = datetime.datetime.now()
    details_log = []
    details_log.append("==================================================\n")
    details_log.append("📸 Takeout Date Restorer Process Log\n")
    details_log.append(f"Execution Date/Time: {start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    details_log.append("==================================================\n\n")

    # ========================================================
    # 新機能: マスターJSONデータベースの事前構築
    # ========================================================
    master_db_by_dir, master_db_global = build_master_json_database(target_zips, details_log)

    completed_base = os.path.join(OUTPUT_DIR, "Date_Restored")
    failed_base = os.path.join(OUTPUT_DIR, "Date_Missing")
    robust_makedirs(completed_base)
    robust_makedirs(failed_base)

    total_json_success = 0
    total_exif_success = 0
    total_failed = 0
    total_errors = 0
    disk_stop_triggered = False

    # 【新機能】最初のZIPファイルのサイズから、必要な空き容量を動的に計算する (5%の安全マージンを追加)
    required_safe_margin_gb = 1.0 # フォールバック用の初期値
    if len(target_zips) > 0:
        first_zip_size_gb = os.path.getsize(get_long_path(target_zips[0])) / (1024 ** 3)
        required_safe_margin_gb = max(first_zip_size_gb * 1.05, 0.5) # 最小でも0.5GBは要求する

    print(f"⚙️ 算出された必要空き容量 (5%マージン含む): {required_safe_margin_gb:.2f} GB / Required free space (incl. 5% margin): {required_safe_margin_gb:.2f} GB")

    for idx, zip_path in enumerate(target_zips):
        # 最後のZIPファイルのみ、そのファイルのサイズで必要容量を再計算する
        if idx == len(target_zips) - 1:
            last_zip_size_gb = os.path.getsize(get_long_path(zip_path)) / (1024 ** 3)
            required_margin_for_this_zip = max(last_zip_size_gb * 1.05, 0.1)
            print(f"\n🔍 [最終ZIPチェック] このZIPの必要空き容量 (5%マージン含む): {required_margin_for_this_zip:.2f} GB / Required free space for this ZIP: {required_margin_for_this_zip:.2f} GB")
        else:
            required_margin_for_this_zip = required_safe_margin_gb

        # 処理開始前に動的基準でディスク容量をチェック
        current_free_before = check_free_space(BASE_DIR)
        if current_free_before < required_margin_for_this_zip:
            print(f"\n🚨🚨🚨 [CRITICAL ERROR] ディスク容量が限界に達しました！ (残り: {current_free_before:.2f} GB / 必要: {required_margin_for_this_zip:.2f} GB) / Disk space has reached its limit! 🚨🚨🚨")
            print("⚠️ これ以降のZIP処理を緊急停止しました。不要なファイルを削除し、空き容量を確保してから再度実行してください。\n⚠️ Process has been stopped. Please free up space and try again.")
            details_log.append("\n[CRITICAL_STOP] Process stopped due to insufficient disk space.\n")
            total_errors += 1
            disk_stop_triggered = True
            break

        print(f"\n🚀 [全体進捗 / Total Progress: {idx + 1}/{len(target_zips)} ZIP]")
        
        js_count, ex_count, f_count, e_count = process_single_zip(
            zip_path, completed_base, failed_base, details_log,
            master_db_by_dir, master_db_global
        )
        
        total_json_success += js_count
        total_exif_success += ex_count
        total_failed += f_count
        total_errors += e_count
        
        current_free = check_free_space(BASE_DIR)
        print(f"📊 ディスク残量 / Free Space: {current_free:.1f} GB")
        
        # 処理後にも動的基準でチェック（最後のファイルでない場合のみ、次のZIPのためのチェックを行う）
        if idx < len(target_zips) - 1:
            if current_free < required_safe_margin_gb:
                print("\n🚨🚨🚨 [CRITICAL WARNING] ディスクの空き容量が不足しているため処理を中止します！ / Disk space is exhausted! Stopping process! 🚨🚨🚨")
                details_log.append("\n[CRITICAL_STOP] Process stopped after ZIP processing due to low disk space.\n")
                disk_stop_triggered = True
                break

    total_success_combined = total_json_success + total_exif_success

    # サマリーテーブルの出力
    print("\n==================================================")
    print(f"📊 最終結果サマリー / Final Summary:")
    print(f"  ├─ 📸 日時復元成功 / Timestamps Restored (Date_Restored) : {total_success_combined} 件 / files")
    print(f"  │    ├─ JSON照合成功 / JSON Matched : {total_json_success} 件 / files")
    print(f"  │    └─ Exif/動画救出 / Exif/Header Restored : {total_exif_success} 件 / files")
    print(f"  ├─ ❓ 日時データなし / No Date Info (Date_Missing)         : {total_failed} 件 / files")
    print(f"  └─ ❌ 処理エラー / Process Errors (Errors)           : {total_errors} 件 / files")
    print("--------------------------------------------------")

    details_log.append("==================================================\n")
    details_log.append("📊 Final Process Summary:\n")
    details_log.append(f"  - Total Processed ZIPs: {len(target_zips)}\n")
    details_log.append(f"  - Total Restored Files: {total_success_combined}\n")
    details_log.append(f"      * By JSON metadata: {total_json_success}\n")
    details_log.append(f"      * By Exif/Internal headers: {total_exif_success}\n")
    details_log.append(f"  - Total Failed Files (No date info): {total_failed}\n")
    details_log.append(f"  - Total Error Files: {total_errors}\n")
    details_log.append("==================================================\n")
    
    timestamp_str = start_time.strftime('%Y%m%d%H%M')
    log_filename = f"3_Restoration_Log_{timestamp_str}.txt"
    log_path = os.path.join(OUTPUT_DIR, log_filename)
    
    log_write_success = True
    log_err_msg = ""
    try:
        with open(get_long_path(log_path), 'w', encoding='utf-8') as log_f:
            log_f.writelines(details_log)
    except Exception as log_err:
        log_write_success = False
        log_err_msg = str(log_err)

    robust_rmtree(TEMP_EXTRACT_DIR)

    # ログファイルの出力またはエラーメッセージの出力
    if log_write_success:
        print(f"📁 すべての処理結果ログを以下に書き出しました / Detailed execution log has been saved to:\n👉 {os.path.join(os.path.basename(OUTPUT_DIR), log_filename)}")
    else:
        print("\n###########################################################################")
        print("🚨🚨🚨 【致命的エラー】詳細ログファイル(*.txt)の保存に失敗しました！ / [FATAL ERROR] Failed to save detailed log file! 🚨🚨🚨")
        print("   原因: ディスクの空き容量が不足しているため、書き込みが拒否されました。\n   Cause: Writing was denied because the disk space is insufficient.")
        print("   対策: 写真を整理するか、本ツールフォルダを空き容量の多い別ドライブへ移動させて再実行してください。\n   Action: Free up space or move this tool folder to another drive with plenty of free space and run again.")
        print(f"   システムエラー詳細 / System error details: {log_err_msg}")
        print("###########################################################################\n")

    print("==================================================")

    # ユーザーの要望に基づき、最終的な「完了/警告」バナーをサマリーおよびログ出力の「後(絶対の最後)」に表示
    if total_errors > 0 or disk_stop_triggered or check_free_space(BASE_DIR) < required_margin_for_this_zip or not log_write_success:
        print("⚠️⚠️⚠️ 処理が完了しましたが、一部または全てのZIP処理でエラー（中断・ファイルスキップ）が発生しました！")
        print("⚠️⚠️⚠️ Process completed, but errors (interruptions/skipped files) occurred during some or all ZIP processing!")
        print("💡 原因のほとんどは【ディスク容量不足】またはファイルロックです。空き容量を確認してください。")
        print("💡 Most causes are [Insufficient Disk Space] or file locks. Please check your free space.")
        print("==================================================")
    else:
        print("🎉🎉🎉 すべての処理が正常に完了しました！ / All processes completed successfully! 🎉🎉🎉")
        print("==================================================")

if __name__ == "__main__":
    process_photos()