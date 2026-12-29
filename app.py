import json
import urllib.parse
from datetime import date, datetime, timedelta
import streamlit as st
from supabase import create_client

st.set_page_config(page_title="FloraPearls Custom Dosage App", page_icon="logo.png", layout="centered", initial_sidebar_state="expanded")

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

# --- SUPABASE DATABASE CONNECTION ---
@st.cache_resource
def get_supabase():
  return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

def load_user_data(user_id):
  sb = get_supabase()
  res = sb.table("users").select("*").eq("user_id", user_id.strip().lower()).execute()
  if res.data:
    return res.data[0]
  return None

def sync_user_data(user_id):
  if not user_id:
    return
  sb = get_supabase()
  payload = {
    "user_id": user_id.strip().lower(),
    "pearls_remaining": max(0, int(st.session_state.number_of_pearls)),
    "saved_dosage": int(st.session_state.saved_dosage),
    "days_interval": int(st.session_state.days_until_reapply),
    "next_date": st.session_state.next_date.strftime("%Y-%m-%d"),
    "plants_json": json.dumps(st.session_state.plants)
  }
  sb.table("users").upsert(payload).execute()

# --- ONE-CLICK GOOGLE CALENDAR LINK ---
def create_gcal_link(target_date, dose_text, remaining_stock, plant_name="FloraPearls"):
  start_str = target_date.strftime("%Y%m%d")
  end_str = (target_date + timedelta(days=1)).strftime("%Y%m%d")
  stock_msg = " ⚠️ Stock is low—reorder FloraPearls soon!" if remaining_stock <= 38 else ""
  params = {
    "action": "TEMPLATE",
    "text": f"🌱 Reapply FloraPearls: {plant_name}",
    "dates": f"{start_str}/{end_str}",
    "details": f"Scheduled reapplication for {plant_name}: {dose_text}.{stock_msg}"
  }
  base_url = "https://" + "calendar." + "google.com" + "/calendar/render?"
  return base_url + urllib.parse.urlencode(params)

# --- SESSION STATE FOR INVENTORY, REMINDERS & PLANTS ---
if "user_id" not in st.session_state:
  st.session_state.user_id = ""
if "number_of_pearls" not in st.session_state:
  st.session_state.number_of_pearls = 0
if "saved_dosage" not in st.session_state:
  st.session_state.saved_dosage = 0
if "days_until_reapply" not in st.session_state:
  st.session_state.days_until_reapply = 28
if "next_date" not in st.session_state:
  st.session_state.next_date = date.today() + timedelta(days=28)
if "plants" not in st.session_state:
  st.session_state.plants = []

# --- TIGHT CENTERED HEADER ---
left, center, right = st.columns([1, 2.4, 1])
with center:
  st.image("logo.png", width=300)
st.markdown("<h2 style='text-align: center; color: #2D5A27; margin-top: -45px;'>Custom Dosage & Reminder App</h2>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #4A5568; margin-top: -10px;'>Precision hydrogel dosing and smart restock tracking for gardeners and farms.</p>", unsafe_allow_html=True)

# --- SIDEBAR: PROFILE, LIVE COUNTDOWN & INVENTORY ---
with st.sidebar:
  st.header("Your Garden / Farm Profile")
  entered_id = st.text_input(
    "Enter a Profile Code to Save/Load:",
    value=st.session_state.user_id,
    placeholder="e.g., green-thumb-22"
  )
  if entered_id.strip():
    st.session_state.user_id = entered_id.strip().lower()
  
  if st.button("Load / Create Profile"):
    if st.session_state.user_id:
      data = load_user_data(st.session_state.user_id)
      if data:
        st.session_state.number_of_pearls = int(data.get("pearls_remaining") or 0)
        st.session_state.saved_dosage = int(data.get("saved_dosage") or 0)
        st.session_state.days_until_reapply = int(data.get("days_interval") or 28)
        st.session_state.next_date = datetime.strptime(str(data["next_date"]), "%Y-%m-%d").date()
        raw_plants = data.get("plants_json")
        if isinstance (raw_plants, list):
          st.session_state.plants = raw_plants
        elif isinstance(raw_plants, str) and raw_plants.strip():
          st.session_state.plants = json.loads(raw_plants)
        else:
          st.session_state.plants = []
        st.rerun()
      else:
        sync_user_data(st.session_state.user_id)
        st.success(f"Profile '{st.session_state.user_id}' created!")
    else:
      st.warning("Please enter a profile code first.")
  
  st.divider()
  st.header("Stock & Live Countdown")
  
  # Live In-App Reminder Countdown (Shows soonest plant if plants exist, else latest single dose)
  if st.session_state.plants:
    soonest = min(st.session_state.plants, key=lambda p: p["next_date"])
    soonest_dt = datetime.strptime(soonest["next_date"], "%Y-%m-%d").date()
    days_left = (soonest_dt - date.today()).days
    if days_left <= 0:
      st.error(f"🚨 **Due Today:** {soonest['name']} ({soonest['dose_label']})")
    elif days_left <= 3:
      st.warning(f"⏳ **In {days_left} day(s):** {soonest['name']} ({soonest_dt.strftime('%b %d')})")
    else:
      st.info(f"📅 **Next Up:** {soonest['name']} in **{days_left} days** ({soonest_dt.strftime('%b %d')})")
  
  st.metric("Pearls Remaining", f"{max(0, st.session_state.number_of_pearls):,}")
  bag_cap = 53864 if st.session_state.number_of_pearls > 190 else 190
  stock_ratio = min(1.0, max(0.0, st.session_state.number_of_pearls / bag_cap))
  st.progress(stock_ratio)
  
  if st.session_state.number_of_pearls <= 0:
    st.error("Out of stock! Reorder FloraPearls.")
  elif st.session_state.number_of_pearls <= 38:
    st.warning("Running low! Reorder FloraPearls.")
  
  if st.button("Demo: Fast-Forward Reminder Date"):
    if st.session_state.saved_dosage > 0:
      st.session_state.number_of_pearls = max(0, st.session_state.number_of_pearls - st.session_state.saved_dosage)
      st.session_state.next_date = date.today() + timedelta(days=st.session_state.days_until_reapply)
      sync_user_data(st.session_state.user_id)
      st.rerun()
  
  st.divider()
  restock_size = st.radio("Restock Bag Size:", ["40 g Pouch (190 pearls)", "25 lb Sack (53,864 pearls)"])
  restock_qty = st.number_input("Bags to add:", min_value=1, value=1, step=1)
  if st.button("Add Bags to Stock"):
    added = restock_qty * (190 if "40 g" in restock_size else 53864)
    st.session_state.number_of_pearls += added
    sync_user_data(st.session_state.user_id)
    st.rerun()

st.divider()

# --- MODE SELECTOR ---
mode = st.radio("Select Your Profile:", ["Home Gardener (Small Scale)", "Large-Scale Farmer (Commercial)"], horizontal=True)

# ==========================================
# MODE 1: HOME GARDENER (YOUR EXACT LOGIC)
# ==========================================
if "Home Gardener" in mode:
  st.subheader("Home Gardener Dosage Calculator")

  plant_type = st.selectbox("What type of plant do you own?", [
    "1) Succulents / herbs",
    "2) Houseplants / basils",
    "3) Tropicals / tomatoes"
  ])
  Plant_Multiplier = 0.6 if plant_type.startswith("1") else (1.0 if plant_type.startswith("2") else 1.3)
  
  soil_type = st.selectbox("What type of soil do you own?", [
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
  
  pot_size = st.selectbox("What is your pot size?", [
    "1) 6 inches",
    "2) 12 inches",
    "3) 12+ inches"
  ])
  Area = 0.2 if pot_size.startswith("1") else (0.78 if pot_size.startswith("2") else 1.4)
  
  climate = st.selectbox("What is your climate like?", [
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
  
  st.success(f"### Final Total Dosage: **{Final_Dosage_For_Gardeners} FloraPearls**")
  st.success(f"### Final Dosage Per Pot/Plant: **{round(Final_Dosage_For_Gardeners / num_pots, 1)} FloraPearls**")
  st.info(f"Reapply every **{Final_Reapplication_Time_For_Gardeners} weeks** — Next date if applied today: **{next_date}**")
  
  plant_nickname = st.text_input("Optional Plant Name (to save to your plant list):", placeholder="e.g., Kitchen Basil or Patio Tomatoes", key="gardener_plant_name")
  
  c1, c2 = st.columns(2)
  with c1:
    if st.button("➕ Apply & Add Plant to List", key="apply_gardener"):
      label = plant_nickname.strip() if plant_nickname.strip() else f"{plant_type.split(') ')[1]} ({num_pots} pot{'s' if num_pots > 1 else ''})"
      st.session_state.number_of_pearls = max(0, st.session_state.number_of_pearls - Final_Dosage_For_Gardeners)
      st.session_state.saved_dosage = Final_Dosage_For_Gardeners
      st.session_state.days_until_reapply = days_until_reapply
      st.session_state.next_date = next_date
      st.session_state.plants.append({
        "name": label,
        "pearls_used": int(Final_Dosage_For_Gardeners),
        "dose_label": f"{Final_Dosage_For_Gardeners} FloraPearls",
        "days_interval": int(days_until_reapply),
        "next_date": next_date.strftime("%Y-%m-%d")
      })
      sync_user_data(st.session_state.user_id)
      st.rerun()
  with c2:
    gcal_url = create_gcal_link(
      next_date,
      f"{Final_Dosage_For_Gardeners} FloraPearls",
      st.session_state.number_of_pearls,
      plant_nickname.strip() or "Garden Plants"
    )
    st.link_button("📅 Add to Google Calendar", gcal_url)

# ==========================================
# MODE 2: LARGE-SCALE FARMER (COMMERCIAL)
# ==========================================
if "Large-Scale Farmer" in mode:
  st.subheader("Large-Scale Farmer Dosage Calculator")

  crop_type = st.selectbox("1. What type of crop are you growing?", [
    "1) Drought-tolerant / grains",
    "2) Row crops / leafy greens",
    "3) High-water produce / orchards"
  ], key="farm_crop")
  Crop_Multiplier = 0.6 if crop_type.startswith("1") else (1.0 if crop_type.startswith("2") else 1.3)
  
  farm_soil = st.selectbox("2. What is your field soil type?", [
    "1) Loam / balanced soil",
    "2) Sandy / fast-draining soil",
    "3) Heavy clay soil"
  ], key="farm_soil")
  if farm_soil.startswith("1"):
    F_Soil_Mult, F_Soil_Time = 1.0, 1.0
  elif farm_soil.startswith("2"):
    F_Soil_Mult, F_Soil_Time = 1.25, 0.85
  else:
    F_Soil_Mult, F_Soil_Time = 0.85, 1.15
  
  farm_climate = st.selectbox("3. What is your regional climate?", [
    "1) Arid / hot",
    "2) Temperate / moderate",
    "3) Wet / tropical"
  ], key="farm_climate")
  if farm_climate.startswith("1"):
    F_Clim_Mult, F_Clim_Time = 1.2, 1.15
  elif farm_climate.startswith("2"):
    F_Clim_Mult, F_Clim_Time = 1.0, 1.0
  else:
    F_Clim_Mult, F_Clim_Time = 0.9, 0.85
  
  Area = st.number_input("4. How many acres are you treating?", min_value=0.5, value=1.0, step=0.5)
  
  Farm_Total_Mult = min(1.5, F_Soil_Mult * F_Clim_Mult * Crop_Multiplier)
  Farm_Time_Mult = max(0.6, min(1.5, F_Soil_Time * F_Clim_Time))
  
  Final_Dosage_For_Farmers_Pounds = round(15 * Area * Farm_Total_Mult, 1)
  Final_Dosage_For_Farmers_Pearls = round(Final_Dosage_For_Farmers_Pounds * (53864 / 25))
  Final_Dosage_For_Farmers_Bags = round(Final_Dosage_For_Farmers_Pounds / 25, 2)
  Final_Reapplication_Time_For_Farmers = round(Baseline_Time * Farm_Time_Mult)
  days_until_reapply = round(Final_Reapplication_Time_For_Farmers * 7)
  next_date = date.today() + timedelta(days=days_until_reapply)
  
  st.success(f"### Final Total Dosage: **{Final_Dosage_For_Farmers_Pounds} lbs** (~**{Final_Dosage_For_Farmers_Bags} Bags** of 25 lb)")
  st.success(f"### Final Dosage Per Acre: **{round(Final_Dosage_For_Farmers_Pounds / Area, 1)} lbs**")
  st.info(f"Reapply every **{Final_Reapplication_Time_For_Farmers} weeks** — Next date if applied today: **{next_date}**")
  
  field_nickname = st.text_input("Optional Field / Crop Name (to save to your list):", placeholder="e.g., South Field Corn", key="farmer_field_name")
  
  c1, c2 = st.columns(2)
  with c1:
    if st.button("➕ Apply & Add Field to List", key="apply_farmer"):
      label = field_nickname.strip() if field_nickname.strip() else f"{crop_type.split(') ')[1]} ({Area} ac)"
      st.session_state.number_of_pearls = max(0, st.session_state.number_of_pearls - Final_Dosage_For_Farmers_Pearls)
      st.session_state.saved_dosage = Final_Dosage_For_Farmers_Pearls
      st.session_state.days_until_reapply = days_until_reapply
      st.session_state.next_date = next_date
      st.session_state.plants.append({
        "name": label,
        "pearls_used": int(Final_Dosage_For_Farmers_Pearls),
        "dose_label": f"{Final_Dosage_For_Farmers_Pounds} lbs ({Final_Dosage_For_Farmers_Bags} bags)",
        "days_interval": int(days_until_reapply),
        "next_date": next_date.strftime("%Y-%m-%d")
      })
      sync_user_data(st.session_state.user_id)
      st.rerun()
  with c2:
    gcal_url = create_gcal_link(
      next_date,
      f"{Final_Dosage_For_Farmers_Pounds} lbs ({Final_Dosage_For_Farmers_Bags} bags)",
      st.session_state.number_of_pearls,
      field_nickname.strip() or "Farm Field"
    )
    st.link_button("📅 Add to Google Calendar", gcal_url)

# ==========================================
# SAVED PLANTS / FIELDS TRACKER
# ==========================================
if st.session_state.plants:
  st.divider()
  st.subheader(f"🌿 My Tracked Plants & Fields ({len(st.session_state.plants)})")
  
  # Display plants 2 cards per row side-by-side
  cols_per_row = 2
  for row_start in range(0, len(st.session_state.plants), cols_per_row):
    row_cols = st.columns(cols_per_row)
    for col_idx in range(cols_per_row):
      idx = row_start + col_idx
      if idx < len(st.session_state.plants):
        plant = st.session_state.plants[idx]
        p_date = datetime.strptime(plant["next_date"], "%Y-%m-%d").date()
        p_days = (p_date - date.today()).days
        status_badge = "🚨 Due today!" if p_days <= 0 else f"in {p_days} days ({p_date.strftime('%b %d')})"
        
        with row_cols[col_idx]:
          with st.container(border=True):
            st.markdown(f"#### 🌱 {plant['name']}")
            st.markdown(f"**Dosage:** {plant['dose_label']}")
            st.markdown(f"**Next Reminder:** {status_badge}")
            
            b1, b2, b3 = st.columns([1.5, 1.3, 0.8])
            with b1:
              if st.button("Reapply", key=f"reapply_plant_{idx}", use_container_width=True):
                st.session_state.number_of_pearls = max(0, st.session_state.number_of_pearls - plant["pearls_used"])
                new_dt = date.today() + timedelta(days=plant["days_interval"])
                st.session_state.plants[idx]["next_date"] = new_dt.strftime("%Y-%m-%d")
                sync_user_data(st.session_state.user_id)
                st.rerun()
            with b2:
              p_gcal = create_gcal_link(p_date, plant["dose_label"], st.session_state.number_of_pearls, plant["name"])
              st.link_button("📅 Calendar", p_gcal, use_container_width=True)
            with b3:
              if st.button("🗑️ Delete", key=f"del_plant_{idx}", use_container_width=True):
                st.session_state.plants.pop(idx)
                sync_user_data(st.session_state.user_id)
                st.rerun()
