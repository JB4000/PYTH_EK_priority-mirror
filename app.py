import streamlit as st


def show_quadrant(title: str) -> None:
    with st.container(border=True):
        st.subheader(title)


st.set_page_config(
    page_title="Priority Mirror",
    layout="wide",
)

st.title("Priority Mirror")

st.write("Reflect on the difference between your intended and lived priorities.")

top_left, top_right = st.columns(2)

with top_left:
    show_quadrant("Important and urgent")

with top_right:
    show_quadrant("Important and not urgent")

bottom_left, bottom_right = st.columns(2)

with bottom_left:
    show_quadrant("Not important and urgent")

with bottom_right:
    show_quadrant("Not important and not urgent")
