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
        object-position: 50% 20% !important;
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
CURATED_INDEX = os.path.join(BASE_DIR, "face_index_curated.json")
DEFAULT_INDEX = os.path.join(BASE_DIR, "face_index.json")
INDEX_FILE = CURATED_INDEX if os.path.exists(CURATED_INDEX) else DEFAULT_INDEX
NAMES_FILE = os.path.join(BASE_DIR, "face_names.json")

COLS_PER_ROW = 8
PAGE_SIZE = 32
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
def load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


data = load_json(INDEX_FILE)
faces = data.get("faces", {})
names_map = load_json(NAMES_FILE) if os.path.exists(NAMES_FILE) else {}

valid_faces = {}
for fid, info in faces.items():
    resolved = resolve_sample_path(info.get("sample_crop"))
    if resolved:
        copied = dict(info)
        copied["_resolved_crop"] = resolved
        copied["_display_name"] = str(names_map.get(fid, "")).strip()
        valid_faces[fid] = copied

query_face = st.query_params.get("face")
if "selected_face" not in st.session_state:
    st.session_state.selected_face = query_face if query_face in valid_faces else None
elif query_face in valid_faces and st.session_state.selected_face != query_face:
    st.session_state.selected_face = query_face

st.link_button("Open", "app/static/test.html")

import streamlit.components.v1 as components
DETAIL_PAGE_SIZE = 32

# --- View 1: Selected Person's Photos ---
if st.session_state.selected_face and st.session_state.selected_face in valid_faces:
    fid = st.session_state.selected_face

    # Reset detail pagination whenever a different face is opened
    if st.session_state.get("_detail_fid") != fid:
        st.session_state["_detail_fid"] = fid
        qp_page = st.query_params.get("photo_page")
        st.session_state["detail_page"] = int(qp_page) if (qp_page and qp_page.isdigit()) else 1

    if st.session_state.get("_last_scrolled_face") != fid:
        components.html(
            """
            <script>
                window.parent.document.querySelector('section.main')?.scrollTo({top: 0, behavior: 'instant'});
                window.parent.scrollTo(0, 0);
            </script>
            """,
            height=1,
        )
        st.session_state["_last_scrolled_face"] = fid

    info = valid_faces[fid]
    urls = info.get("urls", [])
    label = info["_display_name"] or fid

    top_col1, top_col2 = st.columns([1, 6])
    with top_col1:
        if st.button("← Back to All Faces"):
            st.session_state.pop("_last_scrolled_face", None)
            st.session_state.pop("_detail_fid", None)
            st.session_state.pop("detail_page", None)
            st.session_state.selected_face = None
            for k in ("face", "photo_page"):
                if k in st.query_params:
                    del st.query_params[k]
            st.rerun()
        st.image(info["_resolved_crop"], width="stretch")
    with top_col2:
        st.subheader(f"{label} ({fid}) — {len(urls)} photos")
        st.caption("Copy the browser URL to share this person directly. Use 'Open in wfolio' to view in the album.")

    st.divider()

    total_photo_pages = max(1, (len(urls) + DETAIL_PAGE_SIZE - 1) // DETAIL_PAGE_SIZE)
    detail_page = max(1, min(int(st.session_state.get("detail_page", 1)), total_photo_pages))

    if len(urls) > DETAIL_PAGE_SIZE:
        pnav1, pnav2, pnav3 = st.columns([1, 2, 1])
        with pnav1:
            if st.button("← Prev Photos", disabled=(detail_page <= 1), key="detail_prev", width="stretch"):
                st.session_state["detail_page"] = detail_page - 1
                st.query_params["photo_page"] = str(detail_page - 1)
                st.session_state.pop("_last_scrolled_face", None)
                st.rerun()
        with pnav2:
            st.markdown(
                f"<div style='text-align:center;padding-top:6px;'>Photos Page {detail_page} of {total_photo_pages} ({len(urls)} total)</div>",
                unsafe_allow_html=True,
            )
        with pnav3:
            if st.button("Next Photos →", disabled=(detail_page >= total_photo_pages), key="detail_next", width="stretch"):
                st.session_state["detail_page"] = detail_page + 1
                st.query_params["photo_page"] = str(detail_page + 1)
                st.session_state.pop("_last_scrolled_face", None)
                st.rerun()

    start_idx = (detail_page - 1) * DETAIL_PAGE_SIZE
    page_urls = urls[start_idx : start_idx + DETAIL_PAGE_SIZE]

    for i in range(0, len(page_urls), PHOTOS_PER_ROW):
        cols = st.columns(PHOTOS_PER_ROW)
        for col, url in zip(cols, page_urls[i : i + PHOTOS_PER_ROW]):
            with col:
                st.image(url, width="stretch")
                st.link_button("Open in wfolio", url, width="stretch")

## --- View 1: Selected Person's Photos ---
#if st.session_state.selected_face and st.session_state.selected_face in valid_faces:
    #fid = st.session_state.selected_face
    #if st.session_state.get("_last_scrolled_face") != fid:
        #components.html(
            #"""
            #<script>
                #window.parent.document.querySelector('section.main')?.scrollTo({top: 0, behavior: 'instant'});
                #window.parent.scrollTo(0, 0);
            #</script>
            #""",
            #height=1,
        #)
        #st.session_state["_last_scrolled_face"] = fid
    #info = valid_faces[fid]
    #urls = info.get("urls", [])
    #label = info["_display_name"] or fid
#
    #top_col1, top_col2 = st.columns([1, 6])
    #with top_col1:
        #if st.button("← Back to All Faces"):
            #st.session_state.pop("_last_scrolled_face", None)
            #st.session_state.selected_face = None
            #if "face" in st.query_params:
                #del st.query_params["face"]
            #st.rerun()
        #st.image(info["_resolved_crop"], width="stretch")
#
    #with top_col2:
        #st.subheader(f"{label} ({fid}) — {len(urls)} photos")
        #st.caption("Copy the browser URL to share this person directly. Use 'Open in wfolio' to view in the album.")
#
    #st.divider()
#
    #for i in range(0, len(urls), PHOTOS_PER_ROW):
        #cols = st.columns(PHOTOS_PER_ROW)
        #for col, url in zip(cols, urls[i : i + PHOTOS_PER_ROW]):
            #with col:
                #st.image(url, width="stretch")
                #st.link_button("Open in wfolio", url, width="stretch")

# --- View 2: Paginated Grid of All Face Thumbnails ---
else:
    st.write(f"Click the button below a person's photo to view their photos ({len(valid_faces)} faces in {os.path.basename(INDEX_FILE)}).")
    st.write(f":red[**If you know the name of any person, who is as yet unnamed, let me know their face id (face_xxx) and name and I will add it. If you want the high res image of any particular photo, there is no direct way to get it. But if you click on a pic and send me the URL, I may be able to point out to you where to get it from in the wfolio album.**]")

    ctrl1, ctrl2 = st.columns([2, 1])
    with ctrl1:
        search_q = st.text_input("Search by name or face ID", placeholder="e.g. Sarvari or face_009").strip().lower()
    with ctrl2:
        min_photos = st.slider("Minimum photos per person", min_value=1, max_value=20, value=1)

    filtered = []
    for fid, info in valid_faces.items():
        count = info.get("photo_count", len(info.get("urls", [])))
        if count < min_photos:
            continue
        disp = info["_display_name"].lower()
        if search_q and search_q not in fid.lower() and search_q not in disp:
            continue
        filtered.append((fid, info))

    total_pages = max(1, (len(filtered) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = int(st.session_state.get("page", 1))
    page = max(1, min(page, total_pages))

    nav1, nav2, nav3 = st.columns([1, 2, 1])
    with nav1:
        if st.button("← Previous", disabled=(page <= 1), width="stretch"):
            st.session_state.page = page - 1
            st.rerun()
    with nav2:
        st.markdown(
            f"<div style='text-align:center;padding-top:6px;'>Page {page} of {total_pages} ({len(filtered)} matches)</div>",
            unsafe_allow_html=True,
        )
    with nav3:
        if st.button("Next →", disabled=(page >= total_pages), width="stretch"):
            st.session_state.page = page + 1
            st.rerun()

    start = (page - 1) * PAGE_SIZE
    page_items = filtered[start : start + PAGE_SIZE]

    for i in range(0, len(page_items), COLS_PER_ROW):
        cols = st.columns(COLS_PER_ROW)
        for col, (fid, info) in zip(cols, page_items[i : i + COLS_PER_ROW]):
            with col:
                st.image(info["_resolved_crop"], width="stretch")
                count = info.get("photo_count", len(info.get("urls", [])))
                caption = info["_display_name"] or fid
                if st.button(f"{caption} ({count})", key=f"btn_{fid}", width="stretch"):
                    st.session_state.selected_face = fid
                    st.query_params["face"] = fid
                    st.rerun()
