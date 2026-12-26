
import streamlit as st

st.set_page_config(page_title="Streamlit Test", layout="wide")

st.title("Zippto Night Owl")
st.header("Dashboard Test")

st.success("Streamlit is rendering correctly!")

col1, col2, col3 = st.columns(3)

col1.metric("Delivered Orders", "173,726")
col2.metric("Night Orders", "29,343")
col3.metric("Night Margin", "-₹25.62")

st.bar_chart({
    "Orders": [100, 200, 300, 400],
    "Revenue": [150, 250, 350, 450]
})
