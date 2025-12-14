import streamlit as st
import pandas as pd
import hashlib
import os
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="Family Chore Manager",
    page_icon="🏠",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-title {
        font-size: 3rem;
        color: #4ECDC4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .card {
        background: white;
        padding: 1.5rem;
        border-radius: 15px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin: 1rem 0;
        border-left: 5px solid #4ECDC4;
    }
</style>
""", unsafe_allow_html=True)

# Data storage
DATA_FOLDER = "data"
USERS_FILE = os.path.join(DATA_FOLDER, "users.csv")
TASKS_FILE = os.path.join(DATA_FOLDER, "tasks.csv")
REWARDS_FILE = os.path.join(DATA_FOLDER, "rewards.csv")

def init_data():
    if not os.path.exists(DATA_FOLDER):
        os.makedirs(DATA_FOLDER)
    
    # Users file
    if not os.path.exists(USERS_FILE):
        pd.DataFrame(columns=['username', 'password_hash', 'name', 'role', 'points']).to_csv(USERS_FILE, index=False)
    
    # Tasks file
    if not os.path.exists(TASKS_FILE):
        pd.DataFrame(columns=[
            'id', 'child', 'task', 'description', 'points', 
            'status', 'created_date', 'completed_date', 'approved'
        ]).to_csv(TASKS_FILE, index=False)
    
    # Rewards file
    if not os.path.exists(REWARDS_FILE):
        pd.DataFrame(columns=[
            'id', 'name', 'points_required', 'description', 'active'
        ]).to_csv(REWARDS_FILE, index=False)

init_data()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def login_page():
    st.markdown("<h1 class='main-title'>🏠 Family Chore Manager</h1>", unsafe_allow_html=True)
    
    # Check if any users exist
    users = pd.read_csv(USERS_FILE)
    
    if users.empty:
        # First time setup
        st.subheader("👋 Welcome! Create Parent Account")
        
        with st.form("parent_signup"):
            parent_name = st.text_input("Your Name")
            parent_username = st.text_input("Choose Username")
            parent_password = st.text_input("Set Password", type="password")
            confirm_password = st.text_input("Confirm Password", type="password")
            
            if st.form_submit_button("Create Parent Account"):
                if all([parent_name, parent_username, parent_password]):
                    if parent_password == confirm_password:
                        new_user = pd.DataFrame([{
                            'username': parent_username,
                            'password_hash': hash_password(parent_password),
                            'name': parent_name,
                            'role': 'parent',
                            'points': 0
                        }])
                        users = pd.concat([users, new_user], ignore_index=True)
                        users.to_csv(USERS_FILE, index=False)
                        
                        st.session_state.logged_in = True
                        st.session_state.username = parent_username
                        st.success("✅ Parent account created!")
                        st.rerun()
                    else:
                        st.error("Passwords don't match!")
                else:
                    st.error("Please fill all fields!")
        return False
    else:
        # Regular login
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.subheader("🔐 Login")
            
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            
            if st.button("Login", use_container_width=True):
                if authenticate_user(username, password):
                    st.session_state.logged_in = True
                    st.session_state.username = username
                    st.rerun()
                else:
                    st.error("Invalid username or password")
        
        return False

def authenticate_user(username, password):
    users = pd.read_csv(USERS_FILE)
    user_row = users[users['username'] == username]
    
    if not user_row.empty:
        stored_hash = user_row.iloc[0]['password_hash']
        input_hash = hash_password(password)
        return stored_hash == input_hash
    return False

def get_user_role(username):
    users = pd.read_csv(USERS_FILE)
    user_row = users[users['username'] == username]
    if not user_row.empty:
        return user_row.iloc[0]['role']
    return None

def logout():
    for key in ['logged_in', 'username']:
        if key in st.session_state:
            del st.session_state[key]

def parent_dashboard():
    st.sidebar.title("👑 Parent Dashboard")
    
    if st.sidebar.button("Logout"):
        logout()
        st.rerun()
    
    tabs = st.tabs(["Children", "Tasks", "Rewards"])
    
    with tabs[0]:
        st.header("Manage Children")
        
        # Add child
        with st.form("add_child"):
            child_name = st.text_input("Child's Name")
            child_user = st.text_input("Username")
            child_pass = st.text_input("Password", type="password")
            
            if st.form_submit_button("Add Child"):
                if all([child_name, child_user, child_pass]):
                    users = pd.read_csv(USERS_FILE)
                    
                    if child_user in users['username'].values:
                        st.error("Username exists!")
                    else:
                        new_child = pd.DataFrame([{
                            'username': child_user,
                            'password_hash': hash_password(child_pass),
                            'name': child_name,
                            'role': 'child',
                            'points': 0
                        }])
                        users = pd.concat([users, new_child], ignore_index=True)
                        users.to_csv(USERS_FILE, index=False)
                        st.success(f"Added {child_name}!")
                        st.rerun()
        
        # List children
        users = pd.read_csv(USERS_FILE)
        children = users[users['role'] == 'child']
        
        if not children.empty:
            for _, child in children.iterrows():
                st.write(f"**{child['name']}** - Points: {child['points']}")
    
    with tabs[1]:
        st.header("Approve Tasks")
        
        tasks = pd.read_csv(TASKS_FILE)
        pending = tasks[(tasks['status'] == 'completed') & (tasks['approved'] == False)]
        
        if not pending.empty:
            for _, task in pending.iterrows():
                st.write(f"**{task['task']}** by {task['child']} - {task['points']} points")
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Approve", key=f"app_{task['id']}"):
                        tasks.loc[tasks['id'] == task['id'], 'approved'] = True
                        tasks.to_csv(TASKS_FILE, index=False)
                        
                        # Update points
                        users = pd.read_csv(USERS_FILE)
                        users.loc[users['username'] == task['child'], 'points'] += task['points']
                        users.to_csv(USERS_FILE, index=False)
                        
                        st.success("Approved!")
                        st.rerun()
                
                with col2:
                    if st.button("Reject", key=f"rej_{task['id']}"):
                        tasks.loc[tasks['id'] == task['id'], 'status'] = 'rejected'
                        tasks.to_csv(TASKS_FILE, index=False)
                        st.success("Rejected!")
                        st.rerun()
        else:
            st.success("No pending tasks!")
    
    with tabs[2]:
        st.header("Reward Store")
        
        rewards = pd.read_csv(REWARDS_FILE)
        
        # Add reward
        with st.form("add_reward"):
            r_name = st.text_input("Reward Name")
            r_points = st.number_input("Points Required", min_value=1, value=20)
            r_desc = st.text_area("Description")
            
            if st.form_submit_button("Add Reward"):
                if r_name:
                    new_id = len(rewards) + 1 if not rewards.empty else 1
                    new_reward = pd.DataFrame([{
                        'id': new_id,
                        'name': r_name,
                        'points_required': r_points,
                        'description': r_desc,
                        'active': True
                    }])
                    rewards = pd.concat([rewards, new_reward], ignore_index=True)
                    rewards.to_csv(REWARDS_FILE, index=False)
                    st.success(f"Added {r_name}!")
                    st.rerun()
        
        # Show rewards
        if not rewards.empty:
            for _, reward in rewards.iterrows():
                st.write(f"**{reward['name']}** - {reward['points_required']} points")

def child_dashboard():
    username = st.session_state.username
    
    users = pd.read_csv(USERS_FILE)
    child = users[users['username'] == username].iloc[0]
    
    st.sidebar.title(f"🌟 {child['name']}'s Dashboard")
    st.sidebar.write(f"Points: {child['points']}")
    
    if st.sidebar.button("Logout"):
        logout()
        st.rerun()
    
    st.title(f"Welcome, {child['name']}!")
    
    tabs = st.tabs(["Add Task", "My Tasks", "Rewards"])
    
    with tabs[0]:
        st.header("Add Task")
        
        with st.form("new_task"):
            task_name = st.text_input("Task Name")
            task_desc = st.text_area("Description")
            task_points = st.number_input("Points", min_value=1, value=10)
            
            if st.form_submit_button("Add Task"):
                if task_name:
                    tasks = pd.read_csv(TASKS_FILE)
                    new_id = len(tasks) + 1 if not tasks.empty else 1
                    
                    new_task = pd.DataFrame([{
                        'id': new_id,
                        'child': username,
                        'task': task_name,
                        'description': task_desc,
                        'points': task_points,
                        'status': 'pending',
                        'created_date': datetime.now(),
                        'completed_date': None,
                        'approved': False
                    }])
                    
                    tasks = pd.concat([tasks, new_task], ignore_index=True)
                    tasks.to_csv(TASKS_FILE, index=False)
                    st.success("Task added!")
    
    with tabs[1]:
        st.header("My Tasks")
        
        tasks = pd.read_csv(TASKS_FILE)
        my_tasks = tasks[tasks['child'] == username]
        
        if not my_tasks.empty:
            # Pending tasks
            pending = my_tasks[my_tasks['status'] == 'pending']
            if not pending.empty:
                st.subheader("To Do")
                for _, task in pending.iterrows():
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"**{task['task']}** - {task['points']} points")
                    with col2:
                        if st.button("Done", key=f"done_{task['id']}"):
                            tasks.loc[tasks['id'] == task['id'], 'status'] = 'completed'
                            tasks.loc[tasks['id'] == task['id'], 'completed_date'] = datetime.now()
                            tasks.to_csv(TASKS_FILE, index=False)
                            st.success("Waiting for approval!")
                            st.rerun()
            
            # Approved tasks
            approved = my_tasks[my_tasks['approved'] == True]
            if not approved.empty:
                st.subheader("Approved")
                for _, task in approved.iterrows():
                    st.write(f"✅ **{task['task']}** - {task['points']} points earned!")
        else:
            st.info("No tasks yet")
    
    with tabs[2]:
        st.header("Rewards Store")
        
        rewards = pd.read_csv(REWARDS_FILE)
        
        if not rewards.empty:
            st.write(f"You have {child['points']} points")
            
            for _, reward in rewards.iterrows():
                can_afford = child['points'] >= reward['points_required']
                
                st.write(f"**{reward['name']}** - {reward['points_required']} points")
                st.write(reward['description'])
                
                if can_afford:
                    if st.button("Redeem", key=f"redeem_{reward['id']}"):
                        st.success(f"Redeemed {reward['name']}!")
                else:
                    st.write(f"Need {reward['points_required'] - child['points']} more points")
                
                st.divider()

def main():
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    
    if not st.session_state.logged_in:
        login_page()
    else:
        username = st.session_state.username
        role = get_user_role(username)
        
        if role == 'parent':
            parent_dashboard()
        else:
            child_dashboard()

if __name__ == "__main__":
    main()