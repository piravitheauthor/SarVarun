import json
import os

import streamlit as st

st.set_page_config(page_title="SarVarun Wedding Event Photo Finder", layout="wide")

st.markdown(
    """
    <style>
    div[data-testid="stImage"] {
        height: 220px !important;
        overflow: hidden !important;
        border-radius: 8px !important;
    }
    div[data-testid="stImage"] > img {
        width: 100% !important;
        height: 220px !important;
        object-fit: cover !important;
        object-position: 50% 25% !important;
        border-radius: 8px !important;
    }

    @media (max-width: 600px) {
        div[data-testid="stImage"] {
            height: auto !important;
            aspect-ratio: 1 / 1 !important;
        }
        div[data-testid="stImage"] > img {
            width: 100% !important;
            height: 100% !important;
            object-fit: cover !important;
            object-position: 50% 35% !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


st.title("SarVarun Photo Finder")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INDEX_FILE = os.path.join(BASE_DIR, "face_index.json")
COLS_PER_ROW = 8
PHOTOS_PER_ROW = 4


def resolve_sample_path(sample_crop: str | None) -> str | None:
    if not sample_crop:
        return None
    if os.path.isabs(sample_crop) and os.path.exists(sample_crop):
        return sample_crop
    candidate = os.path.join(BASE_DIR, sample_crop)
    if os.path.exists(candidate):
        return candidate
    basename_candidate = os.path.join(BASE_DIR, "face_samples", os.path.basename(sample_crop))
    if os.path.exists(basename_candidate):
        return basename_candidate
    return None


@st.cache_data
def load_index(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


data = load_index(INDEX_FILE)
faces = data.get("faces", {})

valid_faces = {}
for fid, info in faces.items():
    resolved = resolve_sample_path(info.get("sample_crop"))
    if resolved:
        copied = dict(info)
        copied["_resolved_crop"] = resolved
        valid_faces[fid] = copied

if "selected_face" not in st.session_state:
    st.session_state.selected_face = None

# --- View 1: Selected Person's Photos ---
if st.session_state.selected_face and st.session_state.selected_face in valid_faces:
    fid = st.session_state.selected_face
    info = valid_faces[fid]
    urls = info.get("urls", [])

    top_col1, top_col2 = st.columns([1, 6])
    with top_col1:
        if st.button("← Back to All Faces"):
            st.session_state.selected_face = None
            st.rerun()
        st.image(info["_resolved_crop"], width="stretch")
    with top_col2:
        st.subheader(f"{fid} — {len(urls)} photos")
        st.caption("Click any link below to open the original wfolio photo.")

    st.divider()

    for i in range(0, len(urls), PHOTOS_PER_ROW):
        cols = st.columns(PHOTOS_PER_ROW)
        for col, url in zip(cols, urls[i : i + PHOTOS_PER_ROW]):
            with col:
                st.image(url, width="stretch")
                st.link_button("Open in wfolio", url, width="stretch")

# --- View 2: Grid of All Face Thumbnails ---
else:
    st.write(f"Click a person below to see all photos they appear in ({len(valid_faces)} people found).")
    min_photos = st.slider("Minimum photos per person", min_value=1, max_value=20, value=1)

    filtered = [
        (fid, info)
        for fid, info in valid_faces.items()
        if info.get("photo_count", 0) >= min_photos
    ]

    for i in range(0, len(filtered), COLS_PER_ROW):
        cols = st.columns(COLS_PER_ROW)
        for col, (fid, info) in zip(cols, filtered[i : i + COLS_PER_ROW]):
            with col:
                st.image(info["_resolved_crop"], width="stretch")
                if st.button(f"{info['photo_count']} pics", key=f"btn_{fid}", width="stretch"):
                    st.session_state.selected_face = fid
                    st.rerun()
