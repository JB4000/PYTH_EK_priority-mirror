import sqlite3

import streamlit as st
from streamlit_image_coordinates import streamlit_image_coordinates

from database import get_snapshot, get_snapshots, initialize_database, save_snapshot
from matrix import HEIGHT, WIDTH, create_matrix, draw_priority, pixels_to_scores

DISPLAY_WIDTH = 750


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
        st.session_state.unsaved_changes = True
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
            if priority["urgency"] != urgency or priority["importance"] != importance:
                priority["urgency"] = urgency
                priority["importance"] = importance
                st.session_state.unsaved_changes = True

            break

    st.session_state.selected_priority = None


def reset_editor() -> None:
    st.session_state.priorities = []
    st.session_state.reference_priorities = []
    st.session_state.reference_snapshot_id = None
    st.session_state.notes = ""
    st.session_state.reference_notes = ""
    st.session_state.editor_version += 1
    st.session_state.selected_priority = None
    st.session_state.pending_priority = None
    st.session_state.removal_target = None
    st.session_state.unsaved_changes = False


def handle_notes_change(widget_key: str) -> None:
    st.session_state.notes = st.session_state[widget_key]
    st.session_state.unsaved_changes = True


def show_notes() -> None:
    widget_key = f"notes_{st.session_state.editor_version}"

    if st.session_state.reference_snapshot_id is not None:
        with st.expander("Notes and reflection"):
            original_column, reflection_column = st.columns(2)

            with original_column:
                st.markdown("**Original notes**")

                if st.session_state.reference_notes:
                    st.text(st.session_state.reference_notes)
                else:
                    st.caption("No original notes were recorded.")

            with reflection_column:
                st.text_area(
                    "Your reflection",
                    value=st.session_state.notes,
                    placeholder="What actually happened, and what influenced your priorities?",
                    height=180,
                    key=widget_key,
                    on_change=handle_notes_change,
                    args=(widget_key,),
                )

    else:
        with st.expander("Notes"):
            st.text_area(
                "Your notes",
                value=st.session_state.notes,
                placeholder="Why have you arranged your priorities this way?",
                height=180,
                key=widget_key,
                on_change=handle_notes_change,
                args=(widget_key,),
            )


def format_snapshot(snapshot: dict) -> str:
    title = snapshot["title"]
    snapshot_type = snapshot["snapshot_type"].capitalize()
    created_at = snapshot["created_at"]

    return f"{title} — {snapshot_type} — {created_at} UTC — #{snapshot['id']}"


@st.dialog("Save as new map", dismissible=False)
def show_save_dialog() -> None:
    title = st.text_input("Map title", max_chars=100)

    default_type = 1 if st.session_state.reference_snapshot_id is not None else 0

    snapshot_type = st.radio(
        "Map type",
        ["Intention", "Reflection"],
        index=default_type,
        horizontal=True,
    )

    save_column, cancel_column = st.columns(2)

    with save_column:
        save = st.button("Save", type="primary")

    with cancel_column:
        cancel = st.button("Cancel")

    if cancel:
        st.rerun()

    if save:
        title = title.strip()

        if not title:
            st.error("Please enter a map title.")
            return

        reference_id = None

        if snapshot_type == "Reflection":
            reference_id = st.session_state.reference_snapshot_id

        try:
            save_snapshot(
                title,
                snapshot_type.lower(),
                st.session_state.notes,
                st.session_state.priorities,
                reference_snapshot_id=reference_id,
            )
        except (sqlite3.Error, OSError):
            st.error("Could not save the map. Please try again.")
            return

        if snapshot_type == "Intention":
            st.session_state.reference_priorities = []
            st.session_state.reference_snapshot_id = None
            st.session_state.reference_notes = ""

        st.session_state.unsaved_changes = False
        st.session_state.save_message = f"Map saved: {title}"
        st.rerun()


@st.dialog("Start a new map?", dismissible=False)
def show_new_map_dialog() -> None:
    st.warning("Your current map contains unsaved changes.")

    st.write("Starting a new map will discard these changes.")

    discard_column, cancel_column = st.columns(2)

    with discard_column:
        if st.button("Discard and continue"):
            reset_editor()
            st.rerun()

    with cancel_column:
        if st.button("Cancel", type="primary"):
            st.rerun()


@st.dialog("Open map", dismissible=False)
def show_open_dialog() -> None:
    try:
        snapshots = get_snapshots()
    except (sqlite3.Error, OSError):
        st.error("Could not retrieve saved maps.")

        if st.button("Close"):
            st.rerun()

        return

    if not snapshots:
        st.info("You have no saved maps yet.")

        if st.button("Close"):
            st.rerun()

        return

    selected_snapshot = st.selectbox(
        "Select a saved map",
        snapshots,
        format_func=format_snapshot,
    )

    opening_mode = st.radio(
        "Opening mode",
        ["Open map", "Reflect on this map"],
        horizontal=True,
    )

    if opening_mode == "Reflect on this map":
        st.caption("Start a new reflection using this map as your reference.")
    else:
        st.caption("Open an editable copy with its original reference, if available.")

    if st.session_state.unsaved_changes:
        st.warning("Opening another map will discard your current unsaved changes.")
        open_label = "Discard changes and open"
    else:
        open_label = "Open"

    open_column, cancel_column = st.columns(2)

    with open_column:
        open_map = st.button(open_label)

    with cancel_column:
        cancel = st.button("Cancel")

    if cancel:
        st.rerun()

    if open_map:
        try:
            snapshot = get_snapshot(selected_snapshot["id"])

            if snapshot is None:
                st.error("The selected map no longer exists.")
                return

            reference = None

            if opening_mode == "Reflect on this map":
                reference = snapshot
            elif snapshot["reference_snapshot_id"] is not None:
                reference = get_snapshot(snapshot["reference_snapshot_id"])

                if reference is None:
                    st.error("The original reference map could not be found.")
                    return

        except (sqlite3.Error, OSError):
            st.error("Could not open the selected map.")
            return

        reset_editor()
        st.session_state.priorities = snapshot["priorities"]

        if opening_mode == "Open map":
            st.session_state.notes = snapshot["notes"]

        if reference is not None:
            st.session_state.reference_snapshot_id = reference["id"]
            st.session_state.reference_notes = reference["notes"]

            for priority in reference["priorities"]:
                st.session_state.reference_priorities.append(priority.copy())

        st.rerun()


st.set_page_config(
    page_title="Priority Mirror",
    layout="wide",
)

st.subheader("Priority Mirror")

try:
    initialize_database()
    database_available = True
except (sqlite3.Error, OSError):
    database_available = False
    st.error("The database is unavailable. Saving and opening maps are disabled.")

if "save_message" in st.session_state:
    st.toast(st.session_state.save_message)
    del st.session_state.save_message

if "priorities" not in st.session_state:
    st.session_state.priorities = []

if "reference_priorities" not in st.session_state:
    st.session_state.reference_priorities = []

if "reference_snapshot_id" not in st.session_state:
    st.session_state.reference_snapshot_id = None

if "notes" not in st.session_state:
    st.session_state.notes = ""

if "reference_notes" not in st.session_state:
    st.session_state.reference_notes = ""

if "editor_version" not in st.session_state:
    st.session_state.editor_version = 0

if "selected_priority" not in st.session_state:
    st.session_state.selected_priority = None

if "pending_priority" not in st.session_state:
    st.session_state.pending_priority = None

if "removal_target" not in st.session_state:
    st.session_state.removal_target = None

if "unsaved_changes" not in st.session_state:
    st.session_state.unsaved_changes = False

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
                        st.session_state.unsaved_changes = True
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
                            if new_name != selected_name:
                                priority["name"] = new_name
                                st.session_state.unsaved_changes = True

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
    show_reference = st.checkbox("Show original priorities in grey", value=True)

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
    width=DISPLAY_WIDTH,
    key="matrix",
    on_click=handle_matrix_click,
)

editing_in_progress = (
    st.session_state.pending_priority is not None or st.session_state.removal_target is not None
)

save_disabled = not database_available or not st.session_state.priorities or editing_in_progress

open_disabled = not database_available or editing_in_progress

new_column, open_column, save_column = st.columns(3)

with new_column:
    if st.button("New map", disabled=editing_in_progress):
        if st.session_state.unsaved_changes:
            show_new_map_dialog()
        else:
            reset_editor()
            st.rerun()

with open_column:
    if st.button("Open map", disabled=open_disabled):
        show_open_dialog()

with save_column:
    if st.button("Save as new map", disabled=save_disabled):
        show_save_dialog()

show_notes()
