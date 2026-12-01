
import streamlit as st
import pandas as pd
from supabase import create_client

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Car Rental Management System",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>
.stApp {
    background-color: #f5f7fb;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

h1 {
    color: #17365d;
    font-weight: 800;
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #e2e8f0;
    padding: 18px;
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}

div.stButton > button {
    border-radius: 9px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# SUPABASE CONNECTION
# ==========================================

@st.cache_resource
def get_database():

    url = st.secrets["SUPABASE_URL"].strip()
    key = st.secrets["SUPABASE_KEY"].strip()

    if not url.startswith("https://"):
        raise ValueError(
            "Invalid Supabase URL. "
            "Check SUPABASE_URL in Streamlit Secrets."
        )

    return create_client(url, key)


try:
    supabase = get_database()

except Exception as e:

    st.error("Unable to connect to Supabase.")

    st.write("ERROR TYPE:")
    st.code(type(e).__name__)

    st.write("ERROR DETAILS:")
    st.code(str(e))

    st.stop()


# ==========================================
# DATABASE FUNCTIONS
# ==========================================

def get_cars():

    response = (
        supabase.table("cars")
        .select("*")
        .order("id")
        .execute()
    )

    return response.data


def get_rentals():

    response = (
        supabase.table("rentals")
        .select("*")
        .order("rented_at", desc=True)
        .execute()
    )

    return response.data


def rent_vehicle(car_id, customer, days):

    response = supabase.rpc(
        "rent_car",
        {
            "p_car_id": car_id,
            "p_customer": customer,
            "p_days": days
        }
    ).execute()

    return response.data


def return_vehicle(car_id):

    response = supabase.rpc(
        "return_car",
        {
            "p_car_id": car_id
        }
    ).execute()

    return response.data


# ==========================================
# HELPER FUNCTION
# ==========================================

def money(value):

    return f"Rs. {float(value):,.2f}"


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

with st.sidebar:

    st.title("🚗 Car Rental")

    st.caption("Management Dashboard")

    st.divider()

    page = st.radio(
        "MAIN MENU",
        [
            "Dashboard",
            "Available Cars",
            "Rent a Car",
            "Return a Car",
            "Search Car",
            "Rental History"
        ]
    )

    st.divider()

    if st.button(
        "🔄 Refresh Data",
        use_container_width=True
    ):
        st.cache_resource.clear()
        st.rerun()

    st.caption("Powered by Python + Streamlit")


# ==========================================
# LOAD DATABASE DATA
# ==========================================

try:

    cars = get_cars()
    rentals = get_rentals()

except Exception as e:

    st.error("Unable to load database records.")

    st.subheader("Database Error Details")

    st.write("ERROR TYPE:")
    st.code(type(e).__name__)

    st.write("ERROR MESSAGE:")

    st.code(str(e))

    st.info(
        "Please copy the error message and share it "
        "so the database problem can be fixed."
    )

    st.stop()


# ==========================================
# PROCESS DATABASE DATA
# ==========================================

car_lookup = {
    car["id"]: car for car in cars
}

available_cars = [
    car for car in cars
    if car["available"]
]

rented_cars = [
    car for car in cars
    if not car["available"]
]


# ==========================================
# HEADER
# ==========================================

st.title("🚗 Car Rental Management System")

st.caption(
    "Manage vehicles, customers and rental operations."
)

st.divider()


# ==========================================
# DASHBOARD
# ==========================================

if page == "Dashboard":

    st.header("Dashboard Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Cars", len(cars))

    col2.metric(
        "Available Cars",
        len(available_cars)
    )

    col3.metric(
        "Rented Cars",
        len(rented_cars)
    )

    active_rentals = [
        r for r in rentals
        if r["status"] == "Active"
    ]

    col4.metric(
        "Active Rentals",
        len(active_rentals)
    )

    st.divider()

    st.subheader("🚘 Car Inventory")

    if cars:

        df = pd.DataFrame(cars)

        df = df.rename(columns={
            "id": "Car ID",
            "name": "Car Name",
            "type": "Car Type",
            "rent": "Rent Per Day",
            "available": "Availability"
        })

        df["Rent Per Day"] = (
            df["Rent Per Day"].apply(money)
        )

        df["Availability"] = (
            df["Availability"].map({
                True: "Available",
                False: "Rented"
            })
        )

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No cars available in database.")

    st.divider()

    st.subheader("📊 Rental Summary")

    col1, col2 = st.columns(2)

    total_revenue = sum(
        float(r["total"])
        for r in rentals
    )

    col1.metric(
        "Total Rental Records",
        len(rentals)
    )

    col2.metric(
        "Total Booked Rental Value",
        money(total_revenue)
    )


# ==========================================
# AVAILABLE CARS
# ==========================================

elif page == "Available Cars":

    st.header("🚘 Available Cars")

    st.write(
        f"Available vehicles: {len(available_cars)}"
    )

    if available_cars:

        df = pd.DataFrame(available_cars)

        df = df.rename(columns={
            "id": "Car ID",
            "name": "Car Name",
            "type": "Car Type",
            "rent": "Rent Per Day"
        })

        df["Rent Per Day"] = (
            df["Rent Per Day"].apply(money)
        )

        st.dataframe(
            df[[
                "Car ID",
                "Car Name",
                "Car Type",
                "Rent Per Day"
            ]],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning(
            "No cars are currently available."
        )


# ==========================================
# RENT A CAR
# ==========================================

elif page == "Rent a Car":

    st.header("🔑 Rent a Car")

    if available_cars:

        with st.form("rent_form"):

            customer = st.text_input(
                "Customer Name",
                placeholder="Enter customer name"
            )

            car_options = {
                f'{c["id"]} - {c["name"]} '
                f'({money(c["rent"])}/day)': c["id"]
                for c in available_cars
            }

            selected_car = st.selectbox(
                "Select Car",
                list(car_options.keys())
            )

            days = st.number_input(
                "Number of Days",
                min_value=1,
                max_value=365,
                value=1,
                step=1
            )

            car_id = car_options[selected_car]

            selected_vehicle = car_lookup[car_id]

            total = (
                float(selected_vehicle["rent"]) * days
            )

            st.info(
                f"Total Rental Amount: {money(total)}"
            )

            submitted = st.form_submit_button(
                "Confirm Rental",
                type="primary",
                use_container_width=True
            )

            if submitted:

                if not customer.strip():

                    st.error(
                        "Please enter customer name."
                    )

                else:

                    try:

                        result = rent_vehicle(
                            car_id,
                            customer.strip(),
                            int(days)
                        )

                        st.session_state["rental_success"] = (
                            f"Car rented successfully! "
                            f"Rental ID: {result['rental_id']}"
                        )

                        st.rerun()

                    except Exception as e:

                        st.error("Rental failed.")
                        st.code(str(e))


    else:

        st.warning("No cars available for rent.")


# ==========================================
# RENTAL SUCCESS MESSAGE
# ==========================================

if "rental_success" in st.session_state:

    st.success(
        st.session_state.pop("rental_success")
    )


# ==========================================
# RETURN A CAR
# ==========================================

elif page == "Return a Car":

    st.header("↩️ Return a Car")

    if rented_cars:

        car_options = {
            f'{c["id"]} - {c["name"]}': c["id"]
            for c in rented_cars
        }

        with st.form("return_form"):

            selected_car = st.selectbox(
                "Select Rented Car",
                list(car_options.keys())
            )

            submitted = st.form_submit_button(
                "Return Car",
                type="primary",
                use_container_width=True
            )

            if submitted:

                try:

                    result = return_vehicle(
                        car_options[selected_car]
                    )

                    st.session_state["return_success"] = (
                        f'{result["car_name"]} '
                        f'returned successfully!'
                    )

                    st.rerun()

                except Exception as e:

                    st.error("Return failed.")
                    st.code(str(e))

    else:

        st.info(
            "There are no rented cars to return."
        )


# ==========================================
# RETURN SUCCESS MESSAGE
# ==========================================

if "return_success" in st.session_state:

    st.success(
        st.session_state.pop("return_success")
    )


# ==========================================
# SEARCH CAR
# ==========================================

elif page == "Search Car":

    st.header("🔍 Search Car")

    search = st.text_input(
        "Enter Car ID or Car Name",
        placeholder="Example: 1 or Maruti Swift"
    )

    if search.strip():

        results = [
            car for car in cars
            if (
                search.strip().lower()
                in str(car["id"]).lower()
                or search.strip().lower()
                in car["name"].lower()
            )
        ]

        if results:

            for car in results:

                with st.container(border=True):

                    col1, col2 = st.columns([3, 1])

                    with col1:

                        st.subheader(car["name"])

                        st.write(
                            "Car ID:",
                            car["id"]
                        )

                        st.write(
                            "Car Type:",
                            car["type"]
                        )

                        st.write(
                            "Rent Per Day:",
                            money(car["rent"])
                        )

                    with col2:

                        if car["available"]:

                            st.success("Available")

                        else:

                            st.error("Rented")

        else:

            st.warning("No matching car found.")


# ==========================================
# RENTAL HISTORY
# ==========================================

elif page == "Rental History":

    st.header("📋 Rental History")

    if rentals:

        history = []

        for rental in rentals:

            car = car_lookup.get(
                rental["car_id"],
                {}
            )

            history.append({

                "Rental ID": rental["id"],

                "Customer": rental["customer"],

                "Car": car.get(
                    "name",
                    "Unknown"
                ),

                "Days": rental["days"],

                "Rent Per Day": money(
                    rental["rent_per_day"]
                ),

                "Total Amount": money(
                    rental["total"]
                ),

                "Status": rental["status"],

                "Rental Date": rental["rented_at"],

                "Due Date": rental["due_date"],

                "Returned At": (
                    rental["returned_at"] or "-"
                )

            })

        df = pd.DataFrame(history)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        col1, col2 = st.columns(2)

        col1.metric(
            "Total Rentals",
            len(rentals)
        )

        completed = sum(
            1 for r in rentals
            if r["status"] == "Returned"
        )

        col2.metric(
            "Completed Rentals",
            completed
        )

    else:

        st.info(
            "No rental history available."
        )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "© 2026 Car Rental Management System | "
    "Python | Streamlit | Supabase"
)
