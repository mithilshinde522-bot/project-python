import streamlit as st
import pandas as pd

try:
    from supabase import create_client
except ImportError:
    st.error(
        "Supabase package is missing. "
        "Please check requirements.txt and redeploy."
    )
    st.stop()


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Car Rental System",
    page_icon="🚗",
    layout="wide"
)


# ==========================================
# DATABASE CONNECTION
# ==========================================

@st.cache_resource
def get_database():

    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]

    return create_client(url, key)


try:
    supabase = get_database()
    supabase.table("cars").select("id").limit(1).execute()

except Exception as e:
    st.error("Database connection failed.")
    st.exception(e)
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
        {"p_car_id": car_id}
    ).execute()

    return response.data


def money(value):
    return f"Rs. {float(value):,.2f}"


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("🚗 Car Rental")

    page = st.radio(
        "MENU",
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

    st.caption("Car Rental Management System")


# ==========================================
# LOAD DATA
# ==========================================

try:
    cars = get_cars()
    rentals = get_rentals()

except Exception as e:
    st.error("Unable to load database records.")
    st.exception(e)
    st.stop()


car_lookup = {car["id"]: car for car in cars}

available_cars = [
    car for car in cars if car["available"]
]

rented_cars = [
    car for car in cars if not car["available"]
]


# ==========================================
# HEADER
# ==========================================

st.title("🚗 Car Rental Management System")

st.caption(
    "Manage your vehicles, customers and rentals."
)


# ==========================================
# DASHBOARD
# ==========================================

if page == "Dashboard":

    st.header("Dashboard Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Cars", len(cars))
    col2.metric("Available Cars", len(available_cars))
    col3.metric("Rented Cars", len(rented_cars))

    active = [
        r for r in rentals if r["status"] == "Active"
    ]

    col4.metric("Active Rentals", len(active))

    st.divider()

    st.subheader("Car Inventory")

    if cars:

        df = pd.DataFrame(cars)

        df = df.rename(columns={
            "id": "Car ID",
            "name": "Car Name",
            "type": "Type",
            "rent": "Rent Per Day",
            "available": "Availability"
        })

        df["Rent Per Day"] = df["Rent Per Day"].apply(money)

        df["Availability"] = df["Availability"].map({
            True: "Available",
            False: "Rented"
        })

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

    total_revenue = sum(
        float(r["total"]) for r in rentals
    )

    st.metric(
        "Total Booked Rental Value",
        money(total_revenue)
    )


# ==========================================
# AVAILABLE CARS
# ==========================================

elif page == "Available Cars":

    st.header("🚘 Available Cars")

    if available_cars:

        df = pd.DataFrame(available_cars)

        df = df.rename(columns={
            "id": "Car ID",
            "name": "Car Name",
            "type": "Type",
            "rent": "Rent Per Day"
        })

        df["Rent Per Day"] = df["Rent Per Day"].apply(money)

        st.dataframe(
            df[[
                "Car ID",
                "Car Name",
                "Type",
                "Rent Per Day"
            ]],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.warning("No cars available.")


# ==========================================
# RENT A CAR
# ==========================================

elif page == "Rent a Car":

    st.header("🔑 Rent a Car")

    if available_cars:

        with st.form("rent_form"):

            customer = st.text_input("Customer Name")

            options = {
                f'{c["id"]} - {c["name"]} '
                f'({money(c["rent"])}/day)': c["id"]
                for c in available_cars
            }

            selected = st.selectbox(
                "Select Car",
                list(options.keys())
            )

            days = st.number_input(
                "Number of Days",
                min_value=1,
                max_value=365,
                value=1
            )

            car_id = options[selected]

            total = (
                float(car_lookup[car_id]["rent"]) * days
            )

            st.info(f"Total Amount: {money(total)}")

            submit = st.form_submit_button(
                "Confirm Rental",
                type="primary",
                use_container_width=True
            )

            if submit:

                if not customer.strip():

                    st.error("Enter customer name.")

                else:

                    try:

                        result = rent_vehicle(
                            car_id,
                            customer.strip(),
                            int(days)
                        )

                        st.session_state["rent_message"] = (
                            f"Rental successful! "
                            f"Rental ID: {result['rental_id']}"
                        )

                        st.rerun()

                    except Exception as e:
                        st.error(f"Rental failed: {e}")

    else:
        st.warning("No cars available.")


# Show rental success after rerun
if "rent_message" in st.session_state:

    st.success(st.session_state.pop("rent_message"))


# ==========================================
# RETURN A CAR
# ==========================================

elif page == "Return a Car":

    st.header("↩️ Return a Car")

    if rented_cars:

        options = {
            f'{c["id"]} - {c["name"]}': c["id"]
            for c in rented_cars
        }

        with st.form("return_form"):

            selected = st.selectbox(
                "Select Rented Car",
                list(options.keys())
            )

            submit = st.form_submit_button(
                "Return Car",
                type="primary",
                use_container_width=True
            )

            if submit:

                try:

                    result = return_vehicle(options[selected])

                    st.session_state["return_message"] = (
                        f'{result["car_name"]} returned successfully!'
                    )

                    st.rerun()

                except Exception as e:
                    st.error(f"Return failed: {e}")

    else:
        st.info("No rented cars found.")


if "return_message" in st.session_state:

    st.success(st.session_state.pop("return_message"))


# ==========================================
# SEARCH CAR
# ==========================================

elif page == "Search Car":

    st.header("🔍 Search Car")

    search = st.text_input(
        "Enter Car ID or Car Name"
    )

    if search.strip():

        results = [
            c for c in cars
            if search.lower() in str(c["id"]).lower()
            or search.lower() in c["name"].lower()
        ]

        if results:

            for car in results:

                with st.container(border=True):

                    st.subheader(car["name"])

                    st.write("Car ID:", car["id"])
                    st.write("Type:", car["type"])
                    st.write("Rent Per Day:", money(car["rent"]))

                    if car["available"]:
                        st.success("Available")
                    else:
                        st.error("Rented")

        else:
            st.warning("Car not found.")


# ==========================================
# RENTAL HISTORY
# ==========================================

elif page == "Rental History":

    st.header("📋 Rental History")

    if rentals:

        history = []

        for rental in rentals:

            car = car_lookup.get(rental["car_id"], {})

            history.append({
                "Rental ID": rental["id"],
                "Customer": rental["customer"],
                "Car": car.get("name", "Unknown"),
                "Days": rental["days"],
                "Rent Per Day": money(rental["rent_per_day"]),
                "Total": money(rental["total"]),
                "Status": rental["status"],
                "Rental Date": rental["rented_at"],
                "Due Date": rental["due_date"],
                "Returned At": rental["returned_at"] or "-"
            })

        df = pd.DataFrame(history)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No rental history available.")


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "Car Rental System | Python + Streamlit + Supabase"
)
