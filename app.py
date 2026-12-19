import streamlit as st
from streamlit_image_coordinates import streamlit_image_coordinates

from matrix import HEIGHT, WIDTH, create_matrix, draw_priority, pixels_to_scores


def priority_exists(name: str) -> bool:
    for priority in st.session_state.priorities:
        if priority["name"].casefold() == name.casefold():
            return True

    return False


def handle_matrix_click() -> None:
    coordinates = st.session_state.matrix

    x = round(coordinates["x"] / coordinates["width"] * WIDTH)
    y = round(coordinates["y"] / coordinates["height"] * HEIGHT)

    urgency, importance = pixels_to_scores(
        coordinates["x"],
        coordinates["y"],
        coordinates["width"],
        coordinates["height"],
    )

    if st.session_state.pending_priority is not None:
        priority = {
            "name": st.session_state.pending_priority,
            "urgency": urgency,
            "importance": importance,
        }

        st.session_state.priorities.append(priority)
        st.session_state.pending_priority = None
        return

    for name, boundary in st.session_state.boundaries.items():
        left, top, right, bottom = boundary

        if left <= x <= right and top <= y <= bottom:
            if st.session_state.selected_priority == name:
                st.session_state.selected_priority = None
            else:
                st.session_state.selected_priority = name

            return

    if st.session_state.selected_priority is None:
        return

    for priority in st.session_state.priorities:
        if priority["name"] == st.session_state.selected_priority:
            priority["urgency"] = urgency
            priority["importance"] = importance
            break

    st.session_state.selected_priority = None


st.set_page_config(
    page_title="Priority Mirror",
    layout="wide",
)

st.subheader("Priority Mirror")

if "priorities" not in st.session_state:
    st.session_state.priorities = []

if "selected_priority" not in st.session_state:
    st.session_state.selected_priority = None

if "pending_priority" not in st.session_state:
    st.session_state.pending_priority = None

with st.sidebar:
    st.header("Priorities")

    st.caption("Reflect on the difference between your intended and lived priorities.")

    with st.form("add_priority", clear_on_submit=True):
        name = st.text_input("Priority name", max_chars=30)
        submitted = st.form_submit_button("Add priority")

    if submitted:
        name = name.strip()

        if not name:
            st.error("Please enter a priority name.")
        elif priority_exists(name):
            st.error("This priority already exists.")
        else:
            st.session_state.pending_priority = name
            st.session_state.selected_priority = None

    if st.session_state.pending_priority is not None:
        if st.button("Cancel placement"):
            st.session_state.pending_priority = None

        if st.session_state.pending_priority is not None:
            st.info(f"Click the matrix to place: {st.session_state.pending_priority}")


image = create_matrix()

st.session_state.boundaries = {}

for priority in st.session_state.priorities:
    name = priority["name"]

    st.session_state.boundaries[name] = draw_priority(
        image,
        name,
        priority["urgency"],
        priority["importance"],
        selected=name == st.session_state.selected_priority,
    )

streamlit_image_coordinates(
    image,
    width="stretch",
    key="matrix",
    on_click=handle_matrix_click,
)
