import streamlit as st
from streamlit_image_coordinates import streamlit_image_coordinates

from matrix import HEIGHT, WIDTH, create_matrix, draw_priority, pixels_to_scores


def priority_exists(name: str, exclude_name: str | None = None) -> bool:
    for priority in st.session_state.priorities:
        if priority["name"] == exclude_name:
            continue

        if priority["name"].casefold() == name.casefold():
            return True

    return False


def handle_matrix_click() -> None:
    st.session_state.removal_target = None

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

if "reference_priorities" not in st.session_state:
    st.session_state.reference_priorities = []

if "selected_priority" not in st.session_state:
    st.session_state.selected_priority = None

if "pending_priority" not in st.session_state:
    st.session_state.pending_priority = None

if "removal_target" not in st.session_state:
    st.session_state.removal_target = None

with st.sidebar:
    st.header("Priorities")

    st.caption("Reflect on the difference between your intended and lived priorities.")

    if st.session_state.pending_priority is not None:
        st.info(f"Click the matrix to place: {st.session_state.pending_priority}")

        if st.button("Cancel placement"):
            st.session_state.pending_priority = None
            st.rerun()

    elif st.session_state.selected_priority is not None:
        selected_name = st.session_state.selected_priority

        st.subheader(f"Selected priority: {selected_name}")

        if st.session_state.removal_target == selected_name:
            st.warning(f"Remove {selected_name}?")

            if st.button("Confirm removal"):
                for priority in st.session_state.priorities:
                    if priority["name"] == selected_name:
                        st.session_state.priorities.remove(priority)
                        break

                st.session_state.selected_priority = None
                st.session_state.removal_target = None
                st.rerun()

            if st.button("Cancel"):
                st.session_state.removal_target = None
                st.rerun()

        else:
            st.info("Click an empty position on the matrix to move the priority.")

            with st.form("rename_priority"):
                new_name = st.text_input(
                    "Priority name",
                    value=selected_name,
                    max_chars=30,
                    key=f"rename_{selected_name}",
                )
                renamed = st.form_submit_button("Rename priority")

            if renamed:
                new_name = new_name.strip()

                if not new_name:
                    st.error("Please enter a priority name.")
                elif priority_exists(new_name, selected_name):
                    st.error("This priority already exists.")
                else:
                    for priority in st.session_state.priorities:
                        if priority["name"] == selected_name:
                            priority["name"] = new_name
                            break

                    st.session_state.selected_priority = None
                    st.rerun()

            if st.button("Remove priority"):
                st.session_state.removal_target = selected_name
                st.rerun()

            if st.button("Deselect"):
                st.session_state.selected_priority = None
                st.rerun()

    else:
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
                st.rerun()


show_reference = False

if st.session_state.reference_priorities:
    show_reference = st.checkbox("Show original intentions", value=True)

image = create_matrix()

st.session_state.boundaries = {}

# Calculate editable label boundaries before drawing the reference layer.
for priority in st.session_state.priorities:
    name = priority["name"]

    st.session_state.boundaries[name] = draw_priority(
        image,
        name,
        priority["urgency"],
        priority["importance"],
        measure_only=True,
    )

# Draw original priorities behind the editable priorities.
if show_reference:
    editable_boundaries = list(st.session_state.boundaries.values())

    for reference in st.session_state.reference_priorities:
        if reference in st.session_state.priorities:
            continue

        draw_priority(
            image,
            reference["name"],
            reference["urgency"],
            reference["importance"],
            reference=True,
            editable_boundaries=editable_boundaries,
        )

# Draw editable priorities at their original positions.
for priority in st.session_state.priorities:
    name = priority["name"]

    draw_priority(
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
