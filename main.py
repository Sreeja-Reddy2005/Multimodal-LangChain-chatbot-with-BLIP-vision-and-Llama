import streamlit as st
from huggingface_hub import InferenceClient
from langchain_core.language_models.llms import LLM
from langchain_classic.memory import ConversationBufferMemory
from langchain_classic.chains import ConversationChain

from transformers import BlipProcessor, BlipForConditionalGeneration
from PIL import Image
import torch

from auth import login, register

from chat_db import (
    create_tables,
    create_conversation,
    save_message,
    get_conversations,
    get_messages,
    delete_conversation
)

create_tables()

HF_TOKEN = "my_token"



@st.cache_resource
def load_caption_model():

    processor = BlipProcessor.from_pretrained(
        "Salesforce/blip-image-captioning-base"
    )

    model = BlipForConditionalGeneration.from_pretrained(
        "Salesforce/blip-image-captioning-base"
    )

    device = "cuda" if torch.cuda.is_available() else "cpu"

    model.to(device)

    return processor, model, device


processor, caption_model, device = load_caption_model()


def generate_caption(image):

    inputs = processor(image, return_tensors="pt").to(device)

    output = caption_model.generate(**inputs)

    caption = processor.decode(
        output[0],
        skip_special_tokens=True
    )

    return caption


client = InferenceClient(
    model="meta-llama/Meta-Llama-3-8B-Instruct",
    token=HF_TOKEN
)


class HuggingFaceLLM(LLM):

    def _call(self, prompt, stop=None):

        response = client.chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200
        )

        return response.choices[0].message["content"]

    @property
    def _llm_type(self):
        return "huggingface"


llm = HuggingFaceLLM()

memory = ConversationBufferMemory()

conversation = ConversationChain(
    llm=llm,
    memory=memory
)




if "chat" not in st.session_state:
    st.session_state.chat = []

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None

if "chat_summary" not in st.session_state:
    st.session_state.chat_summary = None

if "uploaded_image" not in st.session_state:
    st.session_state.uploaded_image = None


st.title("Multimodal AI Chatbot")




if "user_id" not in st.session_state:

    st.subheader("Login / Register")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    col1, col2 = st.columns(2)

    with col1:

        if st.button("Register"):

            success = register(username, password)

            if success:
                st.success("User registered!")
            else:
                st.error("Username already exists")

    with col2:

        if st.button("Login"):

            user = login(username, password)

            if user:

                st.session_state.user_id = user.id
                st.session_state.chat = []
                st.session_state.conversation_id = None
                st.session_state.chat_summary = None

                st.success("Login successful")
                st.rerun()

            else:
                st.error("Invalid username or password")




else:

   

    st.sidebar.title("Chat History")

    if st.sidebar.button("➕ New Chat"):

        st.session_state.chat = []
        st.session_state.conversation_id = None
        st.session_state.chat_summary = None
        st.session_state.uploaded_image = None

        memory.clear()

        st.rerun()


    conversations = get_conversations(st.session_state.user_id)

    for convo in conversations:

        convo_id = convo[0]
        title = convo[1]

        col1, col2 = st.sidebar.columns([4,1])

        with col1:

            if st.button(title, key=f"chat_{convo_id}"):

                st.session_state.conversation_id = convo_id
                st.session_state.chat = get_messages(convo_id)
                st.session_state.chat_summary = None

        with col2:

            if st.button("🗑", key=f"delete_{convo_id}"):

                delete_conversation(convo_id)

                if st.session_state.conversation_id == convo_id:
                    st.session_state.chat = []
                    st.session_state.conversation_id = None

                st.rerun()


    if st.sidebar.button("Logout"):

        st.session_state.clear()
        st.rerun()


   

    for msg in st.session_state.chat:

        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])


    if st.session_state.chat_summary:

        with st.chat_message("assistant"):
            st.markdown("### Chat Summary")
            st.markdown(st.session_state.chat_summary)


  

    input_col, upload_col = st.columns([8,1])

    with upload_col:

        uploaded_file = st.file_uploader(
            "",
            type=["png","jpg","jpeg"],
            key="image_upload"
        )

        if uploaded_file:

            image = Image.open(uploaded_file).convert("RGB")
            st.session_state.uploaded_image = image


    with input_col:

        prompt = st.chat_input("Ask something")


    summarize_clicked = st.button("Summarize")


   

    if prompt:

        st.session_state.chat.append({
            "role":"user",
            "content":prompt
        })

        with st.chat_message("user"):
            st.markdown(prompt)

            if st.session_state.uploaded_image:
                st.image(st.session_state.uploaded_image, width=250)


        if st.session_state.conversation_id is None:

            title = prompt[:40]

            convo_id = create_conversation(
                st.session_state.user_id,
                title
            )

            st.session_state.conversation_id = convo_id


        save_message(
            st.session_state.conversation_id,
            "user",
            prompt
        )


       

        if st.session_state.uploaded_image:

            caption = generate_caption(
                st.session_state.uploaded_image
            )

            multimodal_prompt = f"""
Image description: {caption}

User question: {prompt}

Explain what is happening in the image and answer clearly.
"""

            response = conversation.predict(input=multimodal_prompt)

            st.session_state.uploaded_image = None

        else:

            response = conversation.predict(input=prompt)


        st.session_state.chat.append({
            "role":"assistant",
            "content":response
        })


        save_message(
            st.session_state.conversation_id,
            "assistant",
            response
        )


        with st.chat_message("assistant"):
            st.markdown(response)


  

    if summarize_clicked:

        if st.session_state.chat:

            full_chat = ""

            for msg in st.session_state.chat:
                full_chat += f"{msg['role']}: {msg['content']}\n"


            summary_prompt = f"""
Summarize the following conversation in 3-4 sentences:

{full_chat}
"""

            summary = conversation.predict(
                input=summary_prompt
            )

            st.session_state.chat_summary = summary

            st.rerun()