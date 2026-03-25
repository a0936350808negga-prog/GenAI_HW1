import streamlit as st
import time
import json
import os
import jieba
import google.generativeai as genai

# ----------------- 1. AI 大腦設定區 -----------------
GOOGLE_API_KEY = "放置gemini的api_key"

# 設定 Gemini 金鑰與選擇模型 (使用輕量快速的 flash 模型)
genai.configure(api_key=GOOGLE_API_KEY)
model = genai.GenerativeModel('gemini-2.5-flash')

# ----------------- 2. 資料庫與記憶邏輯 -----------------
VOCAB_FILE = "my_vocab.json"

def load_vocab():
    if os.path.exists(VOCAB_FILE):
        with open(VOCAB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_vocab(vocab_list):
    with open(VOCAB_FILE, "w", encoding="utf-8") as f:
        json.dump(vocab_list, f, ensure_ascii=False, indent=4)

def extract_and_learn(text):
    current_vocab = load_vocab()
    words = jieba.lcut(text)
    
    stop_words = ["的", "了", "是", "我", "你", "他", "在", "有", "跟", "就", "也", "其實", "覺得", "現在", "可以", "我們", "這個", "什麼", "一個", "而且", "還是", "今天", "遇到", "需要", "非常"]
    
    new_words_added = False
    for word in words:
        if len(word) >= 2 and word not in stop_words and word not in current_vocab:
            current_vocab.append(word)
            new_words_added = True
            
    if new_words_added:
        save_vocab(current_vocab)
    return current_vocab

# ----------------- 3. 前端網頁介面 -----------------
st.set_page_config(page_title="我的專屬 AI", page_icon="🤖")
st.title("🤖 專屬詞彙學習機器人")

# 顯示側邊欄記憶區
learned_words = load_vocab()
with st.sidebar:
    st.header("🧠 AI 記憶區")
    st.write("目前學到的專屬詞彙：")
    if learned_words:
        for w in learned_words:
            st.markdown(f"- **{w}**")
    else:
        st.write("*(目前腦袋空空，快跟我說話吧！)*")

# 初始化對話紀錄
if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.messages.append({"role": "assistant", "content": "嗨！我接上 Gemini 大腦了！請隨便跟我聊天，我會盡量模仿你用過的詞彙喔！"})

# 顯示歷史對話
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 接收使用者輸入
if prompt := st.chat_input("請輸入你的訊息..."):
    # 顯示使用者對話
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # 學習新詞彙
    extract_and_learn(prompt)
    
    # 重新讀取最新的詞彙庫，準備給 AI 參考
    updated_vocab = load_vocab()
    vocab_str = "、".join(updated_vocab) if updated_vocab else "無"

    # ----------------- 4. 提示詞 (Prompt Engineering) -----------------
    system_instruction = f"""
    你現在是一個正在學習使用者說話風格的 AI 助理。
    以下是使用者最近教過你，或是常用的特殊詞彙庫：[{vocab_str}]
    
    請根據使用者的最新問題：「{prompt}」給予專業且友善的回覆。
    **極度重要規則：** 請你在回覆的句子中，盡可能挑選 1 到 3 個上述詞彙庫裡的詞彙來使用，讓回覆看起來像是在模仿使用者的用詞。請確保語句依然通順合理。
    """

    # 呼叫 Gemini API 產生回覆
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        
        try:
            response = model.generate_content(system_instruction)
            full_response = response.text
            
            display_text = ""
            for chunk in full_response.split():
                display_text += chunk + " "
                time.sleep(0.05)
                message_placeholder.markdown(display_text + "▌")
            message_placeholder.markdown(full_response)
            
        except Exception as e:
            # 如果 API 壞掉或忘記填 Key，會顯示錯誤訊息
            full_response = f"哎呀，腦袋連線失敗了，錯誤訊息：{e}"
            message_placeholder.markdown(full_response)

    # 儲存 AI 的回覆並重新整理畫面
    st.session_state.messages.append({"role": "assistant", "content": full_response})
    st.rerun()