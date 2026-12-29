import streamlit as st
from datetime import date, timedelta

st.set_page_config(page_title="FloraPearls Custom Dosage App", page_icon="logo.png", layout="centered")

# --- YOUR EXACT BASELINE CONSTANTS ---
Baseline = 76
Baseline_Time = 4

# --- CUSTOM EARTHY STYLING ---
st.markdown("""
<style>
.stApp { background-color: #F7F9F5; }
h1, h2, h3 { color: #2D5A27; }
[data-testid="stImage"] img {mix-blend-mode: multiply; }
</style>
""", unsafe_allow_html=True)

# --- SESSION STATE FOR INVENTORY & REMINDERS ---
if "number_of_pearls" not in st.session_state:
  st.session_state.number_of_pearls = 0
if "saved_dosage" not in st.session_state:
  st.session_state.saved_dosage = 0
if "days_until_reapply" not in st.session_state:
  st.session_state.days_until_reapply = 28
if "next_date" not in st.session_state:
  st.session_state.next_date = date.today() + timedelta(days=28)

# --- TIGHT CENTERED HEADER ---
left, center, right = st.columns([1, 2.4, 1])
with center:
  st.image("logo.png", width=300)
st.markdown("<h2 style='text-align: center; color: #2D5A27; margin-top: -45px;'>Custom Dosage & Reminder App</h2>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #4A5568; margin-top: -10px; '>Precision hydrogel dosing and smart restock tracking for gardeners and farms.</p>", unsafe_allow_html=True)

# --- SIDEBAR INVENTORY TRACKER ---
with st.sidebar:
  st.header("Stock & Reminders")
  st.metric("Pearls Remaining", f"{max(0, st.session_state.number_of_pearls):,}")
  bag_cap = 53864 if st.session_state.number_of_pearls > 190 else 190
  stock_ratio = min(1.0, max (0.0, st.session_state.number_of_pearls/bag_cap))
  st.progress(stock_ratio)

  if st.session_state.number_of_pearls <= 0:
    st.error("Out of stock! Reorder FloraPearls.")
  elif st.session_state.number_of_pearls <= 38:
    st.warning("Running low! Reorder FloraPearls.")

  if st.button("Demo: Fast-Forward Reminder Date"):
    if st.session_state.saved_dosage > 0:
      st.session_state.number_of_pearls -= st.session_state.saved_dosage
      st.session_state.next_date = date.today() + timedelta(days=st.session_state.days_until_reapply)
      st.rerun()

  st.divider()
  restock_size = st.radio("Restock Bag Size:", ["40 g Pouch (190 pearls)", "25 lb Sack (53,864 pearls)"])
  restock_qty = st.number_input("Bags to add:", min_value=1, value=1, step=1)
  if st.button("Add Bags to Stock"):
    added = restock_qty * (190 if "40 g" in restock_size else 53864)
    st.session_state.number_of_pearls += added
    st.session_state.max_pearls = st.session_state.number_of_pearls
    st.rerun()

st.divider()

# --- MODE SELECTOR ---
mode = st.radio("Select Your Profile:", ["Home Gardener (Small Scale)", "Large-Scale Farmer (Commercial)"], horizontal=True)

def create_ics_file(target_date, dose_text):
  dt_str = target_date.strftime("%Y%m%d")
  return f"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//FloraPearls//Custom Dosage Reminder//EN
BEGIN:VEVENT
DTSTART;VALUE=DATE:{dt_str}
SUMMARY:Reapply FloraPearls & Check Stock
DESCRIPTION:Time to reapply your FloraPearls ({dose_text}) and check your bag inventory!
BEGIN:VALARM
TRIGGER:-PT0M
ACTION:DISPLAY
DESCRIPTION:Reapply FloraPearls today!
END:VALARM
END:EVENT
END:VCALENDAR"""

# ==========================================
# MODE 1: HOME GARDENER (YOUR EXACT LOGIC)
# ==========================================
if "Home Gardener" in mode:
  st.subheader("Home Gardener Dosage Calculator")

  plant_type = st.selectbox("1. What type of plant do you own?", [
  "1) Succulents / herbs",
  "2) Houseplants / basils",
  "3) Tropicals / tomatoes"
  ])
  Plant_Multiplier = 0.6 if plant_type.startswith("1") else (1.0 if plant_type.startswith("2") else 1.3)
  
  soil_type = st.selectbox("2. What type of soil do you own?", [
  "1) Standard potting mix",
  "2) Sandy / succulent mix",
  "3) Heavy clay / garden soil"
  ])
  if soil_type.startswith("1"):
    Soil_Multiplier, Soil_Time_Multiplier = 1.0, 1.0
  elif soil_type.startswith("2"):
    Soil_Multiplier, Soil_Time_Multiplier = 1.25, 0.85
  else:
    Soil_Multiplier, Soil_Time_Multiplier = 0.85, 1.15
  
  pot_size = st.selectbox("3. What is your pot size?", [
  "1) 6 inches",
  "2) 12 inches",
  "3) 12+ inches"
  ])
  Area = 0.2 if pot_size.startswith("1") else (0.78 if pot_size.startswith("2") else 1.4)
  
  climate = st.selectbox("4. What is your climate like?", [
  "1) Arid / hot",
  "2) Temperate / moderate",
  "3) Wet / tropical"
  ])
  if climate.startswith("1"):
    Climate_Multiplier, Climate_Time_Multiplier = 1.2, 1.15
  elif climate.startswith("2"):
    Climate_Multiplier, Climate_Time_Multiplier = 1.0, 1.0
  else:
    Climate_Multiplier, Climate_Time_Multiplier = 0.9, 0.85
  
  num_pots = st.number_input("How many of this plant/pot do you have?", min_value=1, value=1, step=1)
  
  # Your exact multiplier and safety cap math
  Total_Multiplier = Soil_Multiplier * Climate_Multiplier * Plant_Multiplier
  if Total_Multiplier > 1.5:
    Total_Multiplier = 1.5
  
  Reapplication_Total_Multiplier = Soil_Time_Multiplier * Climate_Time_Multiplier
  if Reapplication_Total_Multiplier > 1.5:
    Reapplication_Total_Multiplier = 1.5
  elif Reapplication_Total_Multiplier < 0.6:
    Reapplication_Total_Multiplier = 0.6
  
  Final_Dosage_For_Gardeners = round(Baseline * Area * Total_Multiplier) * num_pots
  Final_Reapplication_Time_For_Gardeners = round(Baseline_Time * Reapplication_Total_Multiplier)
  days_until_reapply = round(Final_Reapplication_Time_For_Gardeners * 7)
  next_date = date.today() + timedelta(days=days_until_reapply)

  st.success(f"### Final Dosage: **{Final_Dosage_For_Gardeners} FloraPearls Total**")
  st.success(f"### Final Dosage: **{Final_Dosage_For_Gardeners/num_pots} FloraPearls Per Plant/Pot**")
  st.info(f" Reapply every **{Final_Reapplication_Time_For_Gardeners} weeks** — Day-of Reminder scheduled for **{next_date}**")
  
  c1, c2 = st.columns(2)
  with c1:
    if st.button("Apply Dosage & Subtract From Stock"):
      st.session_state.number_of_pearls -= Final_Dosage_For_Gardeners
      st.session_state.saved_dosage = Final_Dosage_For_Gardeners
      st.session_state.days_until_reapply = days_until_reapply
      st.session_state.next_date = next_date
      st.rerun()
  with c2:
    st.download_button(
    label="📲 Download Day-Of Calendar Reminder (.ics)",
    data=create_ics_file(next_date, f"{Final_Dosage_For_Gardeners} FloraPearls"),
    file_name="florapearls_reminder.ics",
    mime="text/calendar"
    )

# ==========================================
# MODE 2: LARGE-SCALE FARMER (YOUR EXACT LOGIC)
# ==========================================
if "Large-Scale Farmer" in mode:
  st.subheader("Large-Scale Farmer Dosage Calculator")

  Area = st.number_input("1. How many square feet are in your farmland?", min_value=10.0, value=1000.0, step=50.0)
  
  crop_type = st.selectbox("2. What type of crop / root depth?", [
  "1) Shallow crops / 6 inches",
  "2) Row crops / 12-18 inches",
  "3) Deep trees / 24 inches or more"
  ])
  Crop_Multiplier = 0.8 if crop_type.startswith("1") else (1.0 if crop_type.startswith("2") else 1.3)
  
  soil_type = st.selectbox("3. What type of soil do you own?", [
  "1) Sandy / loamy sand",
  "2) Silt loam",
  "3) Heavy clay"
  ])
  if soil_type.startswith("1"):
    Soil_Multiplier, Soil_Time_Multiplier = 1.25, 0.85
  elif soil_type.startswith("2"):
    Soil_Multiplier, Soil_Time_Multiplier = 1.0, 1.0
  else:
    Soil_Multiplier, Soil_Time_Multiplier = 0.85, 1.15
  
  row_spacing = st.selectbox("4. What is your row spacing method?", [
  "1) Broadcast / tilled",
  "2) Row crops",
  "3) Orchard / tree basins"
  ])
  Spacing_Multiplier = 1.0 if row_spacing.startswith("1") else (0.75 if row_spacing.startswith("2") else 0.5)
  
  climate = st.selectbox("5. What is your climate like?", [
  "1) Arid / hot",
  "2) Temperate / moderate",
  "3) Wet / tropical"
  ])
  if climate.startswith("1"):
    Climate_Multiplier, Climate_Time_Multiplier = 1.2, 1.15
  elif climate.startswith("2"):
    Climate_Multiplier, Climate_Time_Multiplier = 1.0, 1.0
  else:
    Climate_Multiplier, Climate_Time_Multiplier = 0.9, 0.85
  
  irrigation_system = st.selectbox("6. What is your irrigation system like?", [
  "1) Rain-fed / dryland",
  "2) Drip irrigation",
  "3) Overhead sprinkler"
  ])
  if irrigation_system.startswith("1"):
    Irrigation_Multiplier, Irrigation_Time_Multiplier = 1.2, 1.1
  elif irrigation_system.startswith("2"):
    Irrigation_Multiplier, Irrigation_Time_Multiplier = 0.85, 0.95
  else:
    Irrigation_Multiplier, Irrigation_Time_Multiplier = 1.0, 0.85
  
  # Your exact multiplier and safety cap math
  Total_Multiplier = Spacing_Multiplier * Crop_Multiplier * Irrigation_Multiplier * Soil_Multiplier * Climate_Multiplier
  if Total_Multiplier > 1.5:
    Total_Multiplier = 1.5
  
  Reapplication_Total_Multiplier = Soil_Time_Multiplier * Climate_Time_Multiplier * Irrigation_Time_Multiplier
  if Reapplication_Total_Multiplier > 1.5:
    Reapplication_Total_Multiplier = 1.5
  elif Reapplication_Total_Multiplier < 0.6:
    Reapplication_Total_Multiplier = 0.6
  
  Final_Dosage_For_Farmers_Pearls = round(Baseline * Area * Total_Multiplier)
  Final_Dosage_For_Farmers_Pounds = round((Final_Dosage_For_Farmers_Pearls * 0.21) / 453.592, 1)
  Final_Dosage_For_Farmers_Bags = round(Final_Dosage_For_Farmers_Pounds / 25, 1)
  Final_Reapplication_Time_For_Farmers = round(Baseline_Time * Reapplication_Total_Multiplier)
  days_until_reapply = round(Final_Reapplication_Time_For_Farmers * 7)
  next_date = date.today() + timedelta(days=days_until_reapply)
  
  st.success(f"### Final Dosage: **{Final_Dosage_For_Farmers_Pounds} lbs Total** (~**{Final_Dosage_For_Farmers_Bags} Bags Total** of 25 lb)")
  st.success(f"### Final Dosage: **{Final_Dosage_For_Farmers_Pounds/Area} lbs Per Acre** (~**{Final_Dosage_For_Farmers_Bags/Area} Bags Per Acre** of 25 lb)")
  st.info(f" Reapply every **{Final_Reapplication_Time_For_Farmers} weeks** — Day-of Reminder scheduled for **{next_date}**")
  
  c1, c2 = st.columns(2)
  with c1:
    if st.button("Apply Field Dosage & Subtract From Stock"):
      st.session_state.number_of_pearls -= Final_Dosage_For_Farmers_Pearls
      st.session_state.saved_dosage = Final_Dosage_For_Farmers_Pearls
      st.session_state.days_until_reapply = days_until_reapply
      st.session_state.next_date = next_date
      st.rerun()
  with c2:
    st.download_button(
    label="Download Day-Of Calendar Reminder (.ics)",
    data=create_ics_file(next_date, f"{Final_Dosage_For_Farmers_Pounds} lbs ({Final_Dosage_For_Farmers_Bags} bags)"),
    file_name="florapearls_farm_reminder.ics",
    mime="text/calendar"
    )
