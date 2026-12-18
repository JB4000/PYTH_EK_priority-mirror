import streamlit as st
from streamlit_image_coordinates import streamlit_image_coordinates

from matrix import create_matrix, draw_priority, pixels_to_scores

st.set_page_config(
    page_title="Priority Mirror",
    layout="wide",
)

st.title("Priority Mirror")

st.write("Reflect on the difference between your intended and lived priorities.")

image = create_matrix()

coordinates = st.session_state.get("matrix")

if coordinates is not None:
    urgency, importance = pixels_to_scores(
        coordinates["x"],
        coordinates["y"],
        coordinates["width"],
        coordinates["height"],
    )

    draw_priority(image, "Music", urgency, importance)

streamlit_image_coordinates(image, key="matrix")
