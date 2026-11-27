import os
import requests
import streamlit as st
from pydantic_ai import Agent

st.set_page_config(page_title="ProstheticMatch Agent", layout="wide")
st.title("ProstheticMatch AI Agent")
st.write("Ask questions about FDA-classified prosthetic categories, registered GUDID products, comparisons, and MRI safety.")

if "GOOGLE_API_KEY" in st.secrets:
    os.environ["GOOGLE_API_KEY"] = st.secrets["GOOGLE_API_KEY"]


def search_prosthetic_categories(keyword: str) -> dict:
    """Search FDA-classified prosthetic device categories by keyword.

    Args:
        keyword: Search term for a prosthetic type or body part, e.g. 'knee', 'foot', 'arm', or 'hip'.
    """
    url = "https://api.fda.gov/device/classification.json"
    params = {
        "search": "device_name:prosthesis OR device_name:prosthetic",
        "limit": 100
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        results = response.json().get("results", [])
    except Exception:
        return {"error": "Could not reach the openFDA classification API."}

    clean_keyword = keyword.strip().lower()
    matches = []
    class_counts = {"Class I": 0, "Class II": 0, "Class III": 0}

    for device in results:
        name = device.get("device_name") or ""
        definition = device.get("definition") or ""
        if clean_keyword == "" or clean_keyword in name.lower() or clean_keyword in definition.lower():
            dev_class = str(device.get("device_class") or "")
            if dev_class == "1":
                class_counts["Class I"] += 1
            elif dev_class == "2":
                class_counts["Class II"] += 1
            elif dev_class == "3":
                class_counts["Class III"] += 1

            matches.append({
                "device_name": name or "N/A",
                "product_code": device.get("product_code") or "N/A",
                "fda_class": dev_class or "N/A",
                "specialty": device.get("medical_specialty_description") or "N/A",
                "implantable": "Yes" if device.get("implant_flag") == "Y" else "No",
                "definition": definition or "No definition available."
            })

    if len(matches) == 0:
        return {"error": f"No FDA prosthetic categories found matching '{keyword}'."}

    return {
        "keyword": keyword,
        "total_matches": len(matches),
        "class_counts": class_counts,
        "categories": matches[:10]
    }


def get_gudid_products(product_code: str) -> dict:
    """Look up registered GUDID prosthetic products for a given FDA product code.

    Args:
        product_code: Three-letter FDA product code, e.g. 'LZN' or 'KWP'.
    """
    clean_code = product_code.strip().upper()
    url = "https://api.fda.gov/device/udi.json"
    params = {
        "search": f'product_codes.code:"{clean_code}"',
        "limit": 25
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        results = response.json().get("results", [])
    except Exception:
        return {"error": f"No registered GUDID products found for product code '{clean_code}'."}

    if len(results) == 0:
        return {"error": f"No registered GUDID products found for product code '{clean_code}'."}

    products = []
    manufacturer_counts = {}
    for item in results:
        manufacturer = item.get("company_name") or "Unknown"
        manufacturer_counts[manufacturer] = manufacturer_counts.get(manufacturer, 0) + 1
        products.append({
            "Brand Name": item.get("brand_name") or "N/A",
            "Manufacturer": manufacturer,
            "Model": item.get("version_or_model_number") or "N/A",
            "MRI Safety": item.get("mri_safety") or "Not Specified",
            "Status": item.get("commercial_distribution_status") or "N/A"
        })

    return {
        "product_code": clean_code,
        "total_products": len(products),
        "manufacturer_counts": manufacturer_counts,
        "products": products
    }


# Extra Tool 1 (Written with AI assistance): Compares two prosthetic categories side-by-side using openFDA classification data.
def compare_prosthetic_categories(keyword_one: str, keyword_two: str) -> dict:
    """Compare FDA classifications and implant counts between two prosthetic keywords.

    Args:
        keyword_one: First prosthetic keyword to compare, e.g. 'knee'.
        keyword_two: Second prosthetic keyword to compare, e.g. 'hip'.
    """
    # AI-assisted helper logic: reuse search_prosthetic_categories to gather both datasets cleanly
    first_data = search_prosthetic_categories(keyword_one)
    second_data = search_prosthetic_categories(keyword_two)

    if "error" in first_data or "error" in second_data:
        return {
            "error": f"Comparison failed: {first_data.get('error', '')} {second_data.get('error', '')}".strip()
        }

    # AI-assisted aggregation: count implantable vs. external devices for both categories
    first_implant = sum(1 for item in first_data["categories"] if item["implantable"] == "Yes")
    second_implant = sum(1 for item in second_data["categories"] if item["implantable"] == "Yes")

    return {
        "keyword_one": keyword_one,
        "keyword_two": keyword_two,
        "summary": {
            keyword_one: {
                "total_matches": first_data["total_matches"],
                "sample_implantable": first_implant,
                "class_counts": first_data["class_counts"]
            },
            keyword_two: {
                "total_matches": second_data["total_matches"],
                "sample_implantable": second_implant,
                "class_counts": second_data["class_counts"]
            }
        }
    }


# Extra Tool 2 (Written with AI assistance): Summarizes MRI safety statuses for registered GUDID products under a product code.
def check_mri_safety_by_product_code(product_code: str) -> dict:
    """Summarize MRI safety ratings for registered GUDID devices under a product code.

    Args:
        product_code: Three-letter FDA product code, e.g. 'LZN' or 'JWH'.
    """
    # AI-assisted lookup: fetch GUDID records using get_gudid_products
    gudid_data = get_gudid_products(product_code)
    if "error" in gudid_data:
        return {"error": gudid_data["error"]}

    # AI-assisted counting: tally how many registered devices fall into each MRI safety category
    safety_counts = {}
    for product in gudid_data["products"]:
        rating = product["MRI Safety"]
        safety_counts[rating] = safety_counts.get(rating, 0) + 1

    return {
        "product_code": gudid_data["product_code"],
        "total_checked": gudid_data["total_products"],
        "safety_counts": safety_counts,
        "sample_products": gudid_data["products"][:10]
    }


instructions = (
    "You are the ProstheticMatch AI Agent, a biomedical engineering and FDA prosthetic device assistant. "
    "Always use your tools to look up real FDA classification and GUDID product data instead of guessing. "
    "Use search_prosthetic_categories to find device categories and product codes, get_gudid_products to inspect registered products, "
    "compare_prosthetic_categories to compare two prosthetic types, and check_mri_safety_by_product_code to evaluate MRI safety. "
    "Explain results clearly and do not give personal medical advice or diagnose patients."
)

agent = Agent(
    "google:gemini-3.5-flash-lite",
    instructions=instructions,
    tools=[
        search_prosthetic_categories,
        get_gudid_products,
        compare_prosthetic_categories,
        check_mri_safety_by_product_code,
    ],
)

if "agent_messages" not in st.session_state:
    st.session_state.agent_messages = []

if "agent_pydantic_history" not in st.session_state:
    st.session_state.agent_pydantic_history = []

if "agent_tool_calls" not in st.session_state:
    st.session_state.agent_tool_calls = []

if "agent_tool_results" not in st.session_state:
    st.session_state.agent_tool_results = []

prompt = st.chat_input("Ask the ProstheticMatch Agent (e.g., 'Compare knee and hip prosthetics')...")

if prompt:
    st.session_state.agent_messages.append({"role": "user", "content": prompt})
    try:
        result = agent.run_sync(prompt, message_history=st.session_state.agent_pydantic_history)
        st.session_state.agent_pydantic_history = result.all_messages()
        st.session_state.agent_messages.append({"role": "assistant", "content": result.output})

        new_calls = []
        new_results = []
        for message in result.new_messages():
            for part in message.parts:
                if part.part_kind == "tool-call":
                    new_calls.append({"tool": part.tool_name, "args": part.args_as_dict()})
                elif part.part_kind == "tool-return":
                    new_results.append({"tool": part.tool_name, "result": part.content})

        st.session_state.agent_tool_calls = new_calls
        st.session_state.agent_tool_results = new_results
    except Exception as e:
        st.error(e)
        error_text = "Sorry, something went wrong while contacting the AI agent. Please try again."
        st.session_state.agent_messages.append({"role": "assistant", "content": error_text})

chat_tab, steps_tab, results_tab = st.tabs(["Chat", "Agent Steps", "Tool Results"])

with chat_tab:
    for msg in st.session_state.agent_messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

with steps_tab:
    st.subheader("Tools Called in Latest Turn")
    if len(st.session_state.agent_tool_calls) == 0:
        st.info("Ask a question in the Chat tab to see which tools the agent calls.")
    else:
        for index, call in enumerate(st.session_state.agent_tool_calls, start=1):
            with st.container(border=True):
                st.write(f"**Step {index}: `{call['tool']}`**")
                st.write("Arguments:", call["args"])

with results_tab:
    st.subheader("Visualized Tool Results")
    if len(st.session_state.agent_tool_results) == 0:
        st.info("Tool outputs, charts, and tables will appear here after the agent runs a tool.")
    else:
        for item in st.session_state.agent_tool_results:
            tool_name = item["tool"]
            data = item["result"]

            with st.container(border=True):
                if isinstance(data, dict) and "error" in data:
                    st.warning(f"{tool_name}: {data['error']}")
                elif tool_name == "search_prosthetic_categories":
                    st.markdown(f"### FDA Categories Matching '{data['keyword']}'")
                    col1, col2 = st.columns(2)
                    col1.metric("Matching Categories", data["total_matches"])
                    col2.metric("Shown Below", len(data["categories"]))
                    st.write("FDA Class Breakdown")
                    st.bar_chart(data["class_counts"])
                    st.dataframe(data["categories"], use_container_width=True)
                elif tool_name == "get_gudid_products":
                    st.markdown(f"### Registered GUDID Products ({data['product_code']})")
                    st.metric("Products Found", data["total_products"])
                    st.write("Products by Manufacturer")
                    st.bar_chart(data["manufacturer_counts"])
                    st.dataframe(data["products"], use_container_width=True)
                elif tool_name == "compare_prosthetic_categories":
                    k1 = data["keyword_one"]
                    k2 = data["keyword_two"]
                    st.markdown(f"### Comparison: {k1.title()} vs. {k2.title()}")
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric(f"{k1.title()} Matches", data["summary"][k1]["total_matches"])
                        st.write(f"{k1.title()} FDA Classes")
                        st.bar_chart(data["summary"][k1]["class_counts"])
                    with col2:
                        st.metric(f"{k2.title()} Matches", data["summary"][k2]["total_matches"])
                        st.write(f"{k2.title()} FDA Classes")
                        st.bar_chart(data["summary"][k2]["class_counts"])
                elif tool_name == "check_mri_safety_by_product_code":
                    st.markdown(f"### MRI Safety Summary ({data['product_code']})")
                    st.metric("Registered Devices Checked", data["total_checked"])
                    st.write("MRI Safety Status Breakdown")
                    st.bar_chart(data["safety_counts"])
                    st.dataframe(data["sample_products"], use_container_width=True)