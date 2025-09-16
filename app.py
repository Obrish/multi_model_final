# === app.py ===
import streamlit as st
import requests
import time
import io

# st.audio_input handles recording, so we no longer need these imports
# import sounddevice as sd
# import numpy as np
# import scipy.io.wavfile as wav
# import tempfile # No longer needed since st.audio_input returns a file-like object

API_URL = "http://localhost:8000"  # Change this if backend is hosted remotely

st.set_page_config(page_title="PDF Voice & Text Assistant", layout="wide")
st.title("📚 PDF Voice & Text Assistant")

# Session states
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# No longer needed since st.audio_input manages recording state internally
# if "recording" not in st.session_state:
#     st.session_state.recording = False
# if "audio_data" not in st.session_state:
#     st.session_state.audio_data = None

if "speak_answers" not in st.session_state:
    st.session_state.speak_answers = True  # default ON for demo

# === PDF Upload ===
with st.expander("📄 Upload PDF", expanded=True):
    uploaded_pdf = st.file_uploader("Upload your PDF", type="pdf")
    if st.button("Upload and Process PDF") and uploaded_pdf:
        with st.spinner("Processing PDF..."):
            res = requests.post(
                f"{API_URL}/upload-pdf",
                files={"file": (uploaded_pdf.name, uploaded_pdf, "application/pdf")}
            )
        msg_placeholder = st.empty()
        if res.status_code == 200:
            msg_placeholder.success("✅ PDF processed successfully!")
            time.sleep(1)
            st.rerun()
        else:
            try:
                detail = res.json().get("detail", "Unknown error")
            except Exception:
                detail = res.text
            msg_placeholder.error(f"❌ Error: {detail}")
        time.sleep(1)
        st.rerun()

st.divider()

# === Controls ===
colc1, colc2 = st.columns([1, 1])
with colc1:
    st.toggle("🔊 Speak answers (ElevenLabs)", key="speak_answers", value=st.session_state.speak_answers, help="Return audio answers (MP3) using ElevenLabs")
with colc2:
    # Changed the tip to reflect the new method
    st.caption("Tip: Use the microphone widget or upload an audio file below.")

# === Chat Input ===
# Removed the mic button from here since st.audio_input has its own button
col1, col2 = st.columns([10, 1])
with col1:
    user_input = st.text_input("Ask something by typing...", key="text_input")
with col2:
    st.markdown("<div style='height: 12px'></div>", unsafe_allow_html=True)  # spacing
    if st.button("Send", key="send_button"):
        pass # The logic for text input is below, but the button is still needed.

# === Voice Control (Mic) ===
# This entire section is replaced by a single widget and its logic
st.subheader("🎙️ Voice Question")
audio_file = st.audio_input("Record your question", key="audio_record_widget", format="wav", help="Click to start/stop recording from your microphone.")

if audio_file:
    # `audio_file` is a file-like object (BytesIO)
    with st.spinner("🧠 Transcribing and answering..."):
        endpoint = "/voice-chat-audio" if st.session_state.speak_answers else "/voice-chat"
        # The file can be sent directly in the `requests.post` call
        response = requests.post(
            f"{API_URL}{endpoint}",
            files={"audio": ("audio.wav", audio_file, "audio/wav")}
        )

    if response.status_code == 200:
        data = response.json()
        st.session_state.chat_history.append(("You (voice)", data.get("transcribed", "")))
        st.session_state.chat_history.append(("Bot", data.get("answer", "")))

        audio_url = data.get("audio_url")
        if audio_url:
            st.audio(f"{API_URL}{audio_url}", format="audio/mp3")
            st.markdown(f"[⬇️ Download answer audio]({API_URL}{audio_url})")
        # Rerun to update chat history
        st.rerun()
    else:
        try:
            detail = response.json().get("detail", "Unknown error")
        except Exception:
            detail = response.text
        st.error("❌ Voice processing failed: " + detail)

# === Handle Text Input ===
# The text input logic can now be tied to the "Send" button
if st.button("Send") and user_input:
    if st.session_state.speak_answers:
        # Ask text, then TTS it
        with st.spinner("Thinking..."):
            res = requests.get(f"{API_URL}/chat", params={"question": user_input})
        if res.status_code == 200:
            data = res.json()
            st.session_state.chat_history.append(("You", user_input))
            st.session_state.chat_history.append(("Bot", data["answer"]))

            # TTS
            with st.spinner("🔊 Generating audio..."):
                tts_res = requests.post(f"{API_URL}/tts", json={"text": data["answer"]})
            if tts_res.status_code == 200:
                audio_url = tts_res.json().get("audio_url")
                if audio_url:
                    st.audio(f"{API_URL}{audio_url}", format="audio/mp3")
                    st.markdown(f"[⬇️ Download answer audio]({API_URL}{audio_url})")
            else:
                st.error("TTS failed.")
        else:
            try:
                detail = res.json().get("detail", "Unknown error")
            except Exception:
                detail = res.text
            st.error("❌ Chat failed: " + detail)

        # Clear the text input by resetting the key and rerunning
        st.session_state.pop("text_input")
        st.rerun()
    else:
        with st.spinner("Thinking..."):
            res = requests.get(f"{API_URL}/chat", params={"question": user_input})
        if res.status_code == 200:
            data = res.json()
            st.session_state.chat_history.append(("You", user_input))
            st.session_state.chat_history.append(("Bot", data["answer"]))
            st.session_state.pop("text_input")
            st.rerun()
        else:
            try:
                detail = res.json().get("detail", "Unknown error")
            except Exception:
                detail = res.text
            st.error("❌ Chat failed: " + detail)


# === Upload Audio Question (file) ===
# This section is already correctly using st.file_uploader, no changes needed here
with st.expander("🎧 Upload audio question", expanded=False):
    audio_file_uploader = st.file_uploader("Upload an audio question (wav/mp3/m4a)", type=["wav", "mp3", "m4a"])
    if st.button("Ask via uploaded audio") and audio_file_uploader:
        with st.spinner("🧠 Transcribing and answering..."):
            endpoint = "/voice-chat-audio" if st.session_state.speak_answers else "/voice-chat"
            response = requests.post(
                f"{API_URL}{endpoint}",
                files={"audio": (audio_file_uploader.name, audio_file_uploader, audio_file_uploader.type or "audio/wav")}
            )
        if response.status_code == 200:
            data = response.json()
            st.session_state.chat_history.append(("You (uploaded audio)", data.get("transcribed", "")))
            st.session_state.chat_history.append(("Bot", data.get("answer", "")))

            audio_url = data.get("audio_url")
            if audio_url:
                st.audio(f"{API_URL}{audio_url}", format="audio/mp3")
                st.markdown(f"[⬇️ Download answer audio]({API_URL}{audio_url})")
        else:
            try:
                detail = response.json().get("detail", "Unknown error")
            except Exception:
                detail = response.text
            st.error("❌ Voice processing failed: " + detail)

# === Chat History ===
st.markdown("## 💬 Chat History")
for role, message in st.session_state.chat_history:
    if "You" in role:
        st.markdown(f"**🧑 {role}:** {message}")
    else:
        st.markdown(f"**🤖 {role}:** {message}")