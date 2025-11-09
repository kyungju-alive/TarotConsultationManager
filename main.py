# -*- coding: utf-8 -*-

import io
import pandas as pd
from flask import Flask, render_template, request, send_file, redirect, url_for, flash
import os
from datetime import datetime
import random 
import math

app = Flask(__name__)
app.config['DEBUG'] = True
app.secret_key = 'my-tarot-crm-super-secret-key'

LOG_FILE = "consulting_log.csv"
# ⭐️ (1/6) 'ConsultDate' -> 'ConsultDateTime'으로 변경!
CSV_COLUMNS = [
    "Name", "PhoneLast4", "ConsultDateTime", # 👈 (변경!)
    "Topic", "Topic_Other", "ConsultTime", 
    "Content", "Cards"
]
QUOTES = [
    "기록은 기억을 닮는다. 작은 습관이 큰 변화를 만듭니다.",
    "매일의 기록이 내일의 통찰이 됩니다. 저장하는 습관을 기르세요.",
    "작은 메모가 큰 결정을 바꿉니다. 기록은 당신의 성장을 돕습니다.",
    "기록하는 사람은 과거와 약속하고, 미래에 책임집니다.",
    "하루 한 줄의 기록이 일 년의 방향을 바꿉니다."
]
PER_PAGE = 5

# --- (A) '대시보드 + 통계 + 페이지네이션' ---
@app.route("/")
def home():
    logs_list = []
    search_query = request.args.get("search_query", "") 
    total_count = 0
    stats = None 
    pagination = None
    topic_stats = {} 
    
    # ⭐️ (2/6) '오늘 날짜+시간'을 HTML5 폼 형식(YYYY-MM-DDTHH:MM)으로 생성
    today_datetime = datetime.now().strftime("%Y-%m-%dT%H:%M")

    try:
        df = pd.read_csv(LOG_FILE, dtype=str) 
        df = df.fillna('') 
        total_count = len(df)
        
        # ⭐️ (3/6) 'ConsultDateTime'을 기준으로 '날짜 객체' 변환
        df['ConsultDateTime'] = pd.to_datetime(df['ConsultDateTime']) 
        df = df.reset_index() 
        
        topic_counts = df['Topic'].str.split(', ').explode().value_counts()
        topic_stats = topic_counts[topic_counts.index != ''].to_dict()
        
        df_display = df.copy()
        
        if search_query:
            df_display = df_display[
                df_display["Name"].str.contains(search_query, case=False) |
                df_display["PhoneLast4"].str.contains(search_query, case=False) |
                df_display["Topic"].str.contains(search_query, case=False) 
            ]
            if not df_display.empty:
                stats = {
                    "query": search_query,
                    "total": len(df_display),
                    # ⭐️ 통계에도 '시간'까지 표시
                    "recent": df_display['ConsultDateTime'].max().strftime("%Y-%m-%d %H:%M") 
                }
        
        # ⭐️ (4/6) 'ConsultDateTime'을 기준으로 '최신순' 정렬
        df_display = df_display.sort_values(by="ConsultDateTime", ascending=False)
        
        total_logs_found = len(df_display)
        total_pages = math.ceil(total_logs_found / PER_PAGE)
        
        start_index = (page - 1) * PER_PAGE
        end_index = start_index + PER_PAGE
        df_sliced = df_display.iloc[start_index:end_index]
        
        pagination = {
            'page': page, 'total_pages': total_pages,
            'has_prev': page > 1, 'has_next': page < total_pages
        }
        
        # ⭐️ HTML 표기용 '날짜+시간' 문자열로 변환
        df_sliced['ConsultDateTime'] = df_sliced['ConsultDateTime'].dt.strftime("%Y-%m-%d %H:%M")
        logs_list = df_sliced.to_dict('records') 

    except (FileNotFoundError, pd.errors.EmptyDataError):
        pass 

    return render_template(
        "home.html", 
        logs=logs_list, 
        search_query=search_query,
        total_count=total_count, 
        random_quote=random.choice(QUOTES), 
        today_datetime=today_datetime, # ⭐️ (5/6) '오늘 날짜+시간' 전달!
        stats=stats,
        pagination=pagination, 
        topic_stats=topic_stats
    )


# --- (B) '저장' 로직 ---
@app.route("/submit", methods=["POST"]) 
def submit_log():
    
    # ⭐️ (6/6) 'consult_datetime' 폼에서 '날짜+시간' 값을 받음
    consult_datetime_str = request.form.get("consult_datetime", datetime.now().strftime("%Y-%m-%dT%H:%M"))

    log_data = {
        "Name": request.form.get("name"),
        "PhoneLast4": request.form.get("phone"),
        "ConsultDateTime": consult_datetime_str, # 👈 (변경!)
        "Topic": ", ".join(request.form.getlist("topic")),
        "Topic_Other": request.form.get("topic_other", ""),
        "ConsultTime": request.form.get("consult_time", ""),
        "Content": request.form.get("content"),
        "Cards": request.form.get("cards")
    }
    
    # ... (이하 '저장' 로직은 v8.0과 동일, CSV_COLUMNS가 알아서 처리) ...
    df_new_log = pd.DataFrame([log_data])
    file_exists = os.path.isfile(LOG_FILE) and os.path.getsize(LOG_FILE) > 0
    if not file_exists:
        df_new_log.to_csv(LOG_FILE, index=False, encoding="utf-8-sig", columns=CSV_COLUMNS)
    else:
        df_new_log.to_csv(LOG_FILE, mode='a', header=False, index=False, encoding="utf-8-sig", columns=CSV_COLUMNS)
    flash(f"'{log_data['Name']}' 님의 일지가 성공적으로 저장되었습니다.", "success") 
    return redirect(url_for("home"))


# --- (C) '다운로드' 로직 (v8.0과 동일) ---
@app.route("/download")
def download_excel():
    # ... (v8.0 코드와 동일) ...
    try:
        df_all_logs = pd.read_csv(LOG_FILE)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        flash("저장된 로그가 없어 엑셀을 만들 수 없습니다.", "error")
        return redirect(url_for("home"))
    # ... (이하 동일) ...
    output_buffer = io.BytesIO(); df_all_logs.to_excel(output_buffer, sheet_name='전체 상담일지', index=False); output_buffer.seek(0) 
    return send_file(output_buffer, mimetype='...', as_attachment=True, download_name='전체_타로상담일지.xlsx')


# --- (D) '삭제' 로직 (v8.0과 동일) ---
@app.route("/delete/<int:log_id>", methods=["POST"])
def delete_log(log_id):
    # ... (v8.0 코드와 동일) ...
    deleted_name = "알 수 없음"
    try:
        df = pd.read_csv(LOG_FILE, dtype=str); df = df.reset_index() 
        if log_id in df['index'].values:
            deleted_name = df.loc[df['index'] == log_id, 'Name'].values[0] 
            df = df[df['index'] != log_id] 
        df = df.drop(columns=['index']) 
        df.to_csv(LOG_FILE, index=False, encoding="utf-8-sig", columns=CSV_COLUMNS)
        flash(f"'{deleted_name}' 님의 일지가 삭제되었습니다.", "secondary") 
    except (FileNotFoundError, pd.errors.EmptyDataError):
        flash("삭제할 파일이 없습니다.", "error")
    search_query = request.args.get("search_query", ""); page = request.args.get('page', 1, type=int)
    return redirect(url_for('home', search_query=search_query, page=page))


# --- (E/F) '수정' 로직 (v8.0과 동일) ---
# (v8.0 코드가 이미 'log.ConsultDate'를 'log.ConsultDateTime'으로
#  바꿔도 될 만큼 유연하게 짜여있어서, 수정할 필요가 없어요!)

@app.route("/edit/<int:log_id>")
def edit_log(log_id):
    log_data = {}
    try:
        df = pd.read_csv(LOG_FILE, dtype=str); df = df.fillna(''); df = df.reset_index()
        if log_id in df['index'].values:
            log_data = df.loc[df['index'] == log_id].to_dict('records')[0]
            log_data['TopicList'] = log_data['Topic'].split(', ')
        else:
            flash(f"ID {log_id}에 해당하는 로그를 찾을 수 없습니다.", "error")
            return redirect(url_for("home"))
    except (FileNotFoundError, pd.errors.EmptyDataError):
        flash("데이터 파일을 찾을 수 없습니다.", "error")
        return redirect(url_for("home"))
    return render_template("edit.html", log=log_data)


@app.route("/update/<int:log_id>", methods=["POST"])
def update_log(log_id):
    try:
        df = pd.read_csv(LOG_FILE, dtype=str); df = df.fillna(''); df = df.reset_index()
        if log_id in df['index'].values:
            
            # ⭐️ 'consult_datetime'으로 받도록 수정
            new_datetime = request.form.get("consult_datetime")
            
            new_name = request.form.get("name")
            new_phone = request.form.get("phone")
            new_topics = ", ".join(request.form.getlist("topic"))
            new_topic_other = request.form.get("topic_other", "")
            new_time = request.form.get("consult_time", "")
            new_content = request.form.get("content")
            new_cards = request.form.get("cards")
            
            # ⭐️ 'ConsultDateTime' 컬럼에 덮어쓰기
            df.loc[df['index'] == log_id, CSV_COLUMNS] = [
                new_name, new_phone, new_datetime, # 👈 (변경!)
                new_topics, new_topic_other, new_time,
                new_content, new_cards
            ]
            
            df = df.drop(columns=['index'])
            df.to_csv(LOG_FILE, index=False, encoding="utf-8-sig", columns=CSV_COLUMNS)
            flash(f"'{new_name}' 님의 일지가 성공적으로 수정되었습니다.", "success")
        else:
            flash(f"ID {log_id} 로그를 찾을 수 없어 수정에 실패했습니다.", "error")
    except (FileNotFoundError, pd.errors.EmptyDataError):
        flash("데이터 파일을 찾을 수 없어 수정에 실패했습니다.", "error")
    
    search_query = request.args.get("search_query", ""); page = request.args.get('page', 1, type=int)
    return redirect(url_for('home', search_query=search_query, page=page))


if __name__ == "__main__":
    app.run(port=5001)