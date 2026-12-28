from flask import Flask, flash, jsonify, redirect, render_template, request, session, make_response
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import pdfkit
from datetime import datetime
 
app = Flask(__name__)
app.secret_key="K#R#Rana@123"
app.config["TEMPLATES_AUTO_RELOAD"] = True 

conn= sqlite3.connect("studytracker.db",check_same_thread=False)
conn.execute("PRAGMA foreign_keys = ON;")
c = conn.cursor()

@app.route('/')
def index():
   
    return render_template("index.html")

@app.route('/choice',methods=['POST'])
def choice():
    choice=request.form.get('choice') 
    if choice=="login":
        return render_template("login.html")
    elif choice == "signup":
        return render_template("sign_up.html")
    else:
        return "invalide request",400

@app.route('/signup', methods=['GET', 'POST'])
def signup():

    if request.method == "POST":

        user_name = request.form.get('username')
        user_pass = request.form.get('password')
        user_c_pass = request.form.get('c_password')

        if not user_name:
            flash("Username is required!", "error")
            return redirect("/signup")
        elif not user_pass:
            flash("Password is required!", "error")
            return redirect("/signup")
        elif not user_c_pass:
            flash("Confirm password is required!", "error")
            return redirect("/signup")
        elif user_pass != user_c_pass:
            flash("Both passwords must match", "error")
            return redirect("/signup")

        n_pass = generate_password_hash(user_pass)

        row = c.execute(
            "SELECT user_name FROM users WHERE user_name=?",
            (user_name,)
        ).fetchone()

        if row:
            flash("User already exists", "error")
            return redirect("/signup")

        c.execute(
            "INSERT INTO users (user_name, password_hash) VALUES (?, ?)",
            (user_name, n_pass)
        )
        conn.commit()

        row = c.execute(
            "SELECT user_id FROM users WHERE user_name=?",
            (user_name,)
        ).fetchone()

        session["user_id"] = row[0]
        flash("Account created successfully!", "success")
        return redirect("/login")

    return render_template("sign_up.html")





@app.route('/login',methods=['POST','GET'])
def login():

    session.pop("user_id", None)

     
    if request.method=="POST":

        name=request.form.get("username")
        password=request.form.get("password")

        if not name:
            flash("Please Enter User name.","error")
            return render_template("login.html")
        elif not password:
            flash("Please Enter password","error")
            return render_template("login.html")

        c.execute("SELECT user_name FROM users WHERE user_name=?",(name,))
        ne=c.fetchone()
        if not ne:
            flash ("User dont exist please check user_name or sign up","error")
            return render_template("login.html")
        c.execute("SELECT password_hash FROM users WHERE user_name=?",(name,))
        p=c.fetchone()
        if not p or not check_password_hash(p[0], password):
            flash("Incorrect password", "error")
            return render_template("login.html")
        c.execute("SELECT user_id from users where user_name=?",(name,))
        i=c.fetchone()

        session["user_id"]=i[0]
        flash("Login successful!", "success")
        return redirect("/home")
  
    else:
        return render_template("login.html")

   




@app.route('/home')
def home():
    if "user_id" not in session:
        flash("You must log in first!", "error")
        return redirect("/login")

    user_id = session["user_id"]

    # get user name
    c.execute("SELECT user_name FROM users WHERE user_id=?", (user_id,))
    name = c.fetchone()
    if not name:
        flash("User not found!", "error")
        return redirect("/login")

    # -------------------------------
    # FETCH WEEKLY SUB GOALS
    # -------------------------------
    c.execute("""
        SELECT s_goal, s_goal_description, s_status
        FROM sub_goals
        WHERE user_id=? AND is_weekly=1
    """, (user_id,))
    sub_goal_rows = c.fetchall()

    sub_goals = []
    for g in sub_goal_rows:
        sub_goals.append({
            "s_goal": g[0],
            "s_description": g[1],
            "s_status": g[2]
        })

    # -------------------------------
    # FETCH TODAY'S DAILY TASKS
    # -------------------------------
    c.execute("""
        SELECT d.d_task, s.s_goal
        FROM daily_tasks d
        JOIN sub_goals s ON d.s_goal_id = s.s_goal_id
        WHERE d.user_id=? AND d.is_daily=1
    """, (user_id,))
    task_rows = c.fetchall()

    daily_tasks = []
    for t in task_rows:
        daily_tasks.append({
            "d_task": t[0],
            "weekly_goal_name": t[1]
        })

    return render_template(
        "home.html",
        user=name[0],
        sub_goals=sub_goals,
        daily_tasks=daily_tasks
    )



@app.route('/choose_add',methods=['POST','GET'])
def add():
    user_id=session["user_id"]

    if request.method=="POST":
        ans=request.form.get("choice")
        if ans=="main_goal":
            return render_template("main_add.html")      
        elif ans=="go_back":
            return render_template("choice_add.html")
        elif ans=="home_back":
            return redirect('/home')
        
    else:
        return render_template('choice_add.html')
    

@app.route('/add_main_goal',methods=['POST','GET'])
def add_main_goal():
    user_id=session["user_id"]  
    if request.method=="POST":

        m_goal=request.form.get("main_goal")
        m_goal_d=request.form.get("main_goal_d")

        if not m_goal:
            flash("please enter Main Goal","error")
            return render_template('main_add.html')
        elif not m_goal_d:
            flash("please enter Main Goal's discription ","error")
            return render_template('main_add.html')
        mm_goal=m_goal.strip()
        mm_goal_d=m_goal_d.strip()
        if mm_goal=="":
            flash("please enter Main Goal","error")
            return render_template('main_add.html')
        elif mm_goal_d=="":
            flash("please enter Main Goal's discription ","error")
            return render_template('main_add.html')
        
        m_len=len(m_goal.strip())
        m_d_len=len(m_goal_d.strip())

        if m_len<3:
            flash("input is too short (min limit is 3 characters).  ","error")
            return render_template('main_add.html')
        elif m_len>100:        
            flash("input is too long (max limit is 100 characters).","error")
            return render_template('main_add.html')
        elif m_d_len<3:
            flash("input is too short (min limit is 3 characters).  ","error")
            return render_template('main_add.html')
        elif m_d_len>500:
            flash("input is too long (max limit is 500 characters).  ","error")
            return render_template('main_add.html')
        
        
        c.execute("INSERT INTO main_goal (user_id,m_goal,m_goal_description) values(?,?,?) ",(user_id,m_goal,m_goal_d))
        conn.commit()
        flash("Main goal added successfully","success")
        return render_template('main_add.html')
    else:
        return render_template('main_add.html')
    

@app.route('/add_sub_goal', methods=['GET', 'POST'])
def add_sub_goal():
    user_id = session["user_id"]

    # -------------------- GET --------------------
    if request.method == "GET":
        choice = request.args.get("choice")
        select = request.args.get("main_goal_select")
        selected = None

        if choice == "go_back":
            return render_template("choice_add.html")

        c.execute(
            "SELECT m_goal_id, m_goal FROM main_goal WHERE user_id=? AND status!='history'",
            (user_id,)
        )
        main_goals = c.fetchall()

        if choice == "sub_goal" and not select:
            return render_template(
                "sub_add.html",
                main_goals=main_goals,
                selected_goal=None
            )

        if select and select.isdigit():
            selected = int(select)

        name = None
        n = 0
        if selected:
            c.execute(
                "SELECT m_goal FROM main_goal WHERE user_id=? AND m_goal_id=?",
                (user_id, selected)
            )
            row = c.fetchone()
            if row:
                name = row[0]

            c.execute(
                "SELECT COUNT(*) FROM sub_goals WHERE m_goal_id=?",
                (selected,)
            )
            n = c.fetchone()[0]

        return render_template(
            "sub_add.html",
            main_goals=main_goals,
            selected_goal=selected,
            name=name,
            n=n
        )

    # -------------------- POST --------------------
    s_goal = request.form.get("sub_goal")
    s_goal_d = request.form.get("sub_goal_d")
    m_goal_id = request.form.get("selected_goal")

    # basic safety
    if not m_goal_id or not m_goal_id.isdigit():
        flash("Invalid main goal selection", "error")
        return redirect('/add_sub_goal')

    m_goal_id = int(m_goal_id)

    # validation
    if not s_goal or not s_goal.strip():
        flash("Please enter Sub Goal", "error")
        return redirect('/add_sub_goal')

    if not s_goal_d or not s_goal_d.strip():
        flash("Please enter Sub Goal description", "error")
        return redirect('/add_sub_goal')

    s_len = len(s_goal.strip())
    s_d_len = len(s_goal_d.strip())

    if s_len < 3:
        flash("Sub Goal must be at least 3 characters", "error")
        return redirect('/add_sub_goal')
    if s_len > 100:
        flash("Sub Goal cannot exceed 100 characters", "error")
        return redirect('/add_sub_goal')
    if s_d_len < 3:
        flash("Description must be at least 3 characters", "error")
        return redirect('/add_sub_goal')
    if s_d_len > 500:
        flash("Description cannot exceed 500 characters", "error")
        return redirect('/add_sub_goal')

    # insert
    c.execute(
        "INSERT INTO sub_goals (m_goal_id, s_goal, s_goal_description, user_id) VALUES (?,?,?,?)",
        (m_goal_id, s_goal.strip(), s_goal_d.strip(), user_id)
    )
    conn.commit()

    flash("Sub goal added successfully", "success")
    return redirect('/add_sub_goal')

@app.route('/add_daily_task', methods=['GET', 'POST'])
def add_daily_task():
    user_id = session["user_id"]

    # -------------------- GET --------------------
    if request.method == "GET":
        choice = request.args.get("choice")
        m_select = request.args.get("main_goal_select")
        s_select = request.args.get("sub_goal_select")

        m_selected = int(m_select) if m_select and m_select.isdigit() else None
        s_selected = int(s_select) if s_select and s_select.isdigit() else None

        c.execute(
            "SELECT m_goal_id, m_goal FROM main_goal WHERE user_id=? AND status!='history'",
            (user_id,)
        )
        main_goals = c.fetchall()

        sub_goals = []
        name = None
        task_count = 0

        if m_selected:
            c.execute(
                "SELECT s_goal_id, s_goal FROM sub_goals WHERE m_goal_id=?",
                (m_selected,)
            )
            sub_goals = c.fetchall()

        if s_selected:
            c.execute(
                "SELECT s_goal FROM sub_goals WHERE s_goal_id=?",
                (s_selected,)
            )
            row = c.fetchone()
            if row:
                name = row[0]

            c.execute(
                "SELECT COUNT(*) FROM daily_tasks WHERE s_goal_id=?",
                (s_selected,)
            )
            task_count = c.fetchone()[0]

        return render_template(
            "daily_add.html",
            main_goals=main_goals,
            m_selected_goal=m_selected,
            s_selected_goal=s_selected,
            sub_goals=sub_goals,
            name=name,
            n=task_count
        )

    # -------------------- POST --------------------
    daily_task = request.form.get("daily_task")
    s_goal_id = request.form.get("s_selected_goal")
    m_selected = request.form.get("m_selected_goal")

    if not s_goal_id or not m_selected:
        flash("Invalid selection", "error")
        return redirect('/add_daily_task')

    if not daily_task or not daily_task.strip():
        flash("Please enter daily task", "error")
        return redirect('/add_daily_task')

    d_len = len(daily_task.strip())
    if d_len < 3:
        flash("Daily task must be at least 3 characters", "error")
        return redirect('/add_daily_task')
    if d_len > 50:
        flash("Daily task cannot exceed 50 characters", "error")
        return redirect('/add_daily_task')

    c.execute(
        "INSERT INTO daily_tasks (s_goal_id, d_task, user_id) VALUES (?,?,?)",
        (int(s_goal_id), daily_task.strip(), user_id)
    )
    conn.commit()

    flash("Daily task added successfully", "success")
    return redirect('/add_daily_task')
    

@app.route('/goals', methods=['POST', 'GET'])
def goals():
    user_id = session["user_id"]

    if request.method == 'GET':
        c.execute(
            "SELECT m_goal_id, m_goal, m_goal_description, status, progression "
            "FROM main_goal WHERE user_id=? AND status!='history'",
            (user_id,)
        )
        m_goals = c.fetchall()
        goals = []

        for m_goal in m_goals:
            m_goal_id = m_goal[0]

            c.execute("SELECT s_goal_id FROM sub_goals WHERE m_goal_id=?", (m_goal_id,))
            sub_goal_ids = c.fetchall()

            for s_id_tuple in sub_goal_ids:
                s_id = s_id_tuple[0]

                c.execute("SELECT COUNT(*) FROM daily_tasks WHERE s_goal_id=?", (s_id,))
                total_tasks = c.fetchone()[0]

                c.execute(
                    "SELECT COUNT(*) FROM daily_tasks WHERE s_goal_id=? AND d_status='completed'",
                    (s_id,)
                )
                completed_tasks = c.fetchone()[0]

                if total_tasks == 0 or completed_tasks == 0:
                    s_status = 'not started'
                    s_progress = 0
                elif completed_tasks < total_tasks:
                    s_status = 'in progress'
                    s_progress = (completed_tasks / total_tasks) * 100
                else:
                    s_status = 'completed'
                    s_progress = 100

                c.execute(
                    "UPDATE sub_goals SET s_status=?, s_progression=? WHERE s_goal_id=?",
                    (s_status, s_progress, s_id)
                )

        for m_goal in m_goals:
            goal_id = m_goal[0]
            current_status = m_goal[3]

            if current_status == 'history':
                continue

            c.execute("SELECT COUNT(*) FROM sub_goals WHERE m_goal_id=?", (goal_id,))
            total_sub = c.fetchone()[0]

            c.execute(
                "SELECT COUNT(*) FROM sub_goals WHERE m_goal_id=? AND s_status='completed'",
                (goal_id,)
            )
            completed_sub = c.fetchone()[0]

            c.execute(
                "SELECT COUNT(*) FROM sub_goals WHERE m_goal_id=? AND s_status!='not started'",
                (goal_id,)
            )
            sub_with_progress = c.fetchone()[0]

            if total_sub == 0 or sub_with_progress == 0:
                m_status = 'not started'
                m_progress = 0
            elif completed_sub < total_sub:
                m_status = 'in progress'
                m_progress = (completed_sub / total_sub) * 100
            else:
                m_status = 'completed'
                m_progress = 100

            c.execute(
                "UPDATE main_goal SET status=?, progression=? WHERE m_goal_id=?",
                (m_status, m_progress, goal_id)
            )

        conn.commit()

        c.execute(
            "SELECT m_goal_id, m_goal, m_goal_description, status, progression "
            "FROM main_goal WHERE user_id=? AND status!='history'",
            (user_id,)
        )
        m_goals = c.fetchall()

        for m_goal in m_goals:
            m_goal_id = m_goal[0]
            sub_list = []

            c.execute(
                "SELECT s_goal_id, s_goal, s_goal_description, s_progression, s_status "
                "FROM sub_goals WHERE m_goal_id=?",
                (m_goal_id,)
            )
            s_goal_data = c.fetchall()

            for s in s_goal_data:
                sub_list.append({
                    "s_goal_id": s[0],
                    "s_goal": s[1],
                    "s_goal_description": s[2],
                    "s_progression": s[3],
                    "s_status": s[4],
                })

            goals.append({
                "m_goal_id": m_goal[0],
                "m_name": m_goal[1],
                "m_description": m_goal[2],
                "m_status": m_goal[3],
                "m_progress": m_goal[4],
                "sub_goals": sub_list
            })

        return render_template("goals.html", goals=goals)

    else:
        return render_template("goals.html")
    

@app.route('/weekly_goals', methods=['GET', 'POST'])
def weekly_goals():
    user_id = session["user_id"]

    # -------------------------------------------------
    # 1. FETCH CURRENT WEEKLY GOALS (ACTIVE ONLY)
    # -------------------------------------------------
    c.execute("""
        SELECT s_goal_id
        FROM sub_goals
        WHERE user_id=? AND is_weekly=1
    """, (user_id,))
    weekly_goal_ids = [row[0] for row in c.fetchall()]

    # -------------------------------------------------
    # 2. UPDATE STATUS + PROGRESSION FOR EACH WEEKLY GOAL
    # -------------------------------------------------
    for s_id in weekly_goal_ids:

        # total daily tasks
        c.execute("SELECT COUNT(*) FROM daily_tasks WHERE s_goal_id=?", (s_id,))
        total_tasks = c.fetchone()[0]

        # completed daily tasks
        c.execute("""
            SELECT COUNT(*) FROM daily_tasks
            WHERE s_goal_id=? AND d_status='completed'
        """, (s_id,))
        completed_tasks = c.fetchone()[0]

        # calculate progress
        if total_tasks == 0:
            progress = 0
        else:
            progress = completed_tasks / total_tasks

        progress_percent = progress * 100

        # decide status + visibility
        if completed_tasks == total_tasks and total_tasks != 0:
            status = 'completed'
            is_weekly = 0      # 🔴 REMOVE FROM WEEKLY TAB
        elif completed_tasks > 0:
            status = 'in progress'
            is_weekly = 1
        else:
            status = 'not started'
            is_weekly = 1

        # update weekly goal
        c.execute("""
            UPDATE sub_goals
            SET s_status=?, s_progression=?, is_weekly=?
            WHERE s_goal_id=?
        """, (status, progress_percent, is_weekly, s_id))

        # ensure active daily tasks show "in progress"
        c.execute("""
            UPDATE daily_tasks
            SET d_status='in progress'
            WHERE s_goal_id=? AND is_daily=1 AND d_status!='completed'
        """, (s_id,))

    conn.commit()

    # -------------------------------------------------
    # 3. RE-FETCH WEEKLY GOALS AFTER UPDATE (CRITICAL)
    # -------------------------------------------------
    c.execute("""
        SELECT s_goal_id, s_goal, s_goal_description, s_status, s_progression
        FROM sub_goals
        WHERE user_id=? AND is_weekly=1
    """, (user_id,))
    updated_goals = c.fetchall()

    # -------------------------------------------------
    # 4. BUILD DATA FOR TEMPLATE
    # -------------------------------------------------
    sub_goals = []

    for goal in updated_goals:
        s_id = goal[0]

        c.execute("""
            SELECT d_task, d_status
            FROM daily_tasks
            WHERE s_goal_id=?
        """, (s_id,))
        tasks = c.fetchall()

        tasks_list = []
        for task in tasks:
            tasks_list.append({
                "d_task": task[0],
                "d_status": task[1]
            })

        sub_goals.append({
            "s_goal": goal[1],
            "s_description": goal[2],
            "s_status": goal[3],
            "s_progression": goal[4],
            "daily_tasks": tasks_list
        })

    return render_template("weekly_goals.html", sub_goals=sub_goals)
     
    


@app.route('/add_weekly_goals', methods=['POST', 'GET'])
def add_weekly_goals():
    user_id = session["user_id"]

    if request.method == 'GET':
        c.execute(
            "SELECT m_goal_id, m_goal, m_goal_description, status FROM main_goal WHERE user_id=? AND status!='history'",
            (user_id,)
        )
        m_goals = c.fetchall()
        goals = []

        for m_goal in m_goals:
            m_id = m_goal[0]
            sub_list = []

            c.execute("""
                SELECT s_goal_id, s_goal, s_goal_description
                FROM sub_goals
                WHERE m_goal_id=? 
                  AND s_status='not started'
                  AND is_weekly=0
            """, (m_id,))
            s_goal_data = c.fetchall()

            for s in s_goal_data:
                s_id = s[0]
                c.execute(
                    "SELECT COUNT(d_task) FROM daily_tasks WHERE s_goal_id=?",
                    (s_id,)
                )
                tasks = c.fetchone()[0]

                sub_list.append({
                    "s_goal_id": s[0],
                    "s_goal": s[1],
                    "s_goal_description": s[2],
                    "s_tasks": tasks
                })

            #  ONLY CHANGE — FILTER EMPTY MAIN GOALS
            if sub_list:
                goals.append({
                    "m_goal_id": m_goal[0],
                    "m_name": m_goal[1],
                    "m_description": m_goal[2],
                    "m_status": m_goal[3],
                    "sub_goals": sub_list
                })

        return render_template("add_weekly_goals.html", goals=goals)

    # ---------------- POST ---------------- #

    else:
        weekly_goal = request.form.get("s_goal_id")

        c.execute(
            "SELECT COUNT(*) FROM sub_goals WHERE user_id=? AND is_weekly=1",
            (user_id,)
        )
        no_weekly = c.fetchone()[0]

        if no_weekly < 2:
            c.execute("""
                UPDATE sub_goals
                SET is_weekly=1, s_status='in progress'
                WHERE s_goal_id=?
            """, (weekly_goal,))
            conn.commit()
        else:
            flash("Weekly Goal Limit of 2 is Full", "error")

        # reload page (same rough logic as before)
        c.execute(
            "SELECT m_goal_id, m_goal, m_goal_description, status FROM main_goal WHERE user_id=? AND status!='history'",
            (user_id,)
        )
        m_goals = c.fetchall()
        goals = []

        for m_goal in m_goals:
            m_id = m_goal[0]
            sub_list = []

            c.execute("""
                SELECT s_goal_id, s_goal, s_goal_description
                FROM sub_goals
                WHERE m_goal_id=? 
                  AND s_status='not started'
                  AND is_weekly=0
            """, (m_id,))
            s_goal_data = c.fetchall()

            for s in s_goal_data:
                s_id = s[0]
                c.execute(
                    "SELECT COUNT(d_task) FROM daily_tasks WHERE s_goal_id=?",
                    (s_id,)
                )
                tasks = c.fetchone()[0]

                sub_list.append({
                    "s_goal_id": s[0],
                    "s_goal": s[1],
                    "s_goal_description": s[2],
                    "s_tasks": tasks
                })

            #  SAME FILTER HERE
            if sub_list:
                goals.append({
                    "m_goal_id": m_goal[0],
                    "m_name": m_goal[1],
                    "m_description": m_goal[2],
                    "m_status": m_goal[3],
                    "sub_goals": sub_list
                })

        return render_template("add_weekly_goals.html", goals=goals)
    


@app.route('/daily_tasks', methods=['GET', 'POST'])
def daily_goal():
    user_id = session["user_id"]

    if request.method == 'POST':
        d_goal_id = request.form.get("d_goal_id")

        c.execute("""
            UPDATE daily_tasks
            SET is_daily = 0,
                d_status = 'completed'
            WHERE d_task_id = ? AND user_id = ?
        """, (d_goal_id, user_id))

        conn.commit()
        return redirect("/daily_tasks")

    # GET request
    c.execute("""
        SELECT d_task_id, d_task
        FROM daily_tasks
        WHERE is_daily = 1 AND user_id = ?
    """, (user_id,))

    tasks = c.fetchall()
    return render_template("daily_tasks.html", tasks=tasks)



@app.route('/add_daily_tasks',methods=['GET','POST'])
def add_daily_goal():
    if request.method=='GET':
        user_id=session["user_id"]
        c.execute("SELECT s_goal_id,s_goal,s_goal_description,s_status,s_progression from sub_goals where user_id=? AND is_weekly=1",(user_id,))
        goals=c.fetchall()
        sub_goals=[]
        for goal in goals:
            sub_goal_id=goal[0]
            c.execute("SELECT d_task_id , d_task , d_status from daily_tasks WHERE s_goal_id=? AND d_status='not started' AND is_daily=0",(sub_goal_id,))
            tasks=c.fetchall()
            tasks_list=[]
            for task in tasks:
                tasks_list.append({
                    "d_task_id":task[0],
                    "d_task": task[1],
                    "d_status":task[2],
                })
            sub_goals.append({
                "s_goal":goal[1],
                "s_description":goal[2],
                "s_status":goal[3],
                "s_progression":goal[4],
                "daily_tasks":tasks_list
            })
            

        return render_template("add_daily_tasks.html",sub_goals=sub_goals)
    else:
        user_id=session["user_id"]
        daily_goal_id=request.form.get("d_task_id")
        c.execute("SELECT count(is_daily) from daily_tasks where user_id=? AND is_daily=1",(user_id,))
        no_daily=c.fetchone()[0]


        if no_daily < 5:
                c.execute("update daily_tasks set is_daily=1 , d_status='in progress' WHERE d_task_id=? ",(daily_goal_id,))
                conn.commit()
        else:
                flash("Daily Tasks Limit of 5 is Full","error")
                return redirect('/add_daily_tasks')

        
        c.execute("SELECT s_goal_id,s_goal,s_goal_description,s_status,s_progression from sub_goals where user_id=? AND is_weekly=1",(user_id,))
        goals=c.fetchall()
        sub_goals=[]
        for goal in goals:
            sub_goal_id=goal[0]
            c.execute("SELECT d_task_id , d_task , d_status from daily_tasks WHERE s_goal_id=? AND d_status='not started' AND is_daily=0 ",(sub_goal_id,))
            tasks=c.fetchall()
            tasks_list=[]
            for task in tasks:
                tasks_list.append({
                    "d_task_id":task[0],
                    "d_task": task[1],
                    "d_status":task[2],
                })
            sub_goals.append({
                "s_goal":goal[1],
                "s_description":goal[2],
                "s_status":goal[3],
                "s_progression":goal[4],
                "daily_tasks":tasks_list
            })

            

        

           
               




        
            

        return render_template("add_daily_tasks.html",sub_goals=sub_goals)
    






@app.route("/move_completed_to_history", methods=["POST"])
def move_completed_to_history():
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    # Get all main goals of this user
    c.execute("""
        SELECT m_goal_id
        FROM main_goal
        WHERE user_id = ?
          AND status != 'history'
    """, (user_id,))
    main_goals = c.fetchall()

    for (m_goal_id,) in main_goals:
        # Count total sub-goals
        c.execute("""
            SELECT COUNT(*)
            FROM sub_goals
            WHERE m_goal_id = ?
        """, (m_goal_id,))
        total = c.fetchone()[0]

        # Count completed sub-goals
        c.execute("""
            SELECT COUNT(*)
            FROM sub_goals
            WHERE m_goal_id = ?
              AND s_status = 'completed'
        """, (m_goal_id,))
        completed = c.fetchone()[0]

        # If all sub-goals are completed, move to history
        if total > 0 and total == completed:
            c.execute("""
                UPDATE main_goal
                SET status = 'history',
                    updated_at = CURRENT_TIMESTAMP
                WHERE m_goal_id = ?
            """, (m_goal_id,))

    conn.commit()
    return redirect("/goals")

@app.route('/history')
def history():

    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    c.execute(
        "SELECT m_goal_id, m_goal, m_goal_description, status, progression "
        "FROM main_goal WHERE user_id=? AND status='history'",
        (user_id,)
    )

    m_goals = c.fetchall()

    goals = []

    for m_goal in m_goals:

        m_goal_id = m_goal[0]

        sub_list = []

        c.execute(
            "SELECT s_goal_id, s_goal, s_goal_description, s_progression, s_status "
            "FROM sub_goals WHERE m_goal_id=?",
            (m_goal_id,)
        )

        s_goal_data = c.fetchall()

        for s in s_goal_data:

            sub_list.append({
                "s_goal_id": s[0],
                "s_goal": s[1],
                "s_goal_description": s[2],
                "s_progression": s[3],
                "s_status": s[4],
            })

        goals.append({
            "m_goal_id": m_goal[0],
            "m_name": m_goal[1],
            "m_description": m_goal[2],
            "m_status": m_goal[3],
            "m_progress": m_goal[4],
            "sub_goals": sub_list
        })

    return render_template("history.html", goals=goals)

@app.route("/export_report")
def export_report():

    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    # Get username
    c.execute("SELECT user_name FROM users WHERE user_id=?", (user_id,))
    row = c.fetchone()
    if not row:
        return redirect("/login")

    user = row[0]

    # Current date
    today = datetime.now().strftime("%d %B %Y")

    # Statistics
    c.execute("SELECT COUNT(*) FROM main_goal WHERE user_id=?", (user_id,))
    total_goals = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM main_goal WHERE user_id=? AND status='history'", (user_id,))
    completed_goals = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM sub_goals WHERE user_id=?", (user_id,))
    total_sub_goals = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM sub_goals WHERE user_id=? AND is_weekly=1", (user_id,))
    weekly_goals = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM daily_tasks WHERE user_id=?", (user_id,))
    total_tasks = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM daily_tasks WHERE user_id=? AND is_daily=1", (user_id,))
    active_tasks = c.fetchone()[0]

    # Active Main Goals
    c.execute("""
        SELECT m_goal, status, progression
        FROM main_goal
        WHERE user_id=? AND status!='history'
    """, (user_id,))
    goals = c.fetchall()

    # Weekly Goals
    c.execute("""
        SELECT s_goal, s_status, s_progression
        FROM sub_goals
        WHERE user_id=? AND is_weekly=1
    """, (user_id,))
    weekly = c.fetchall()

    # Daily Tasks
    c.execute("""
        SELECT d_task, d_status
        FROM daily_tasks
        WHERE user_id=? AND is_daily=1
    """, (user_id,))
    tasks = c.fetchall()

    # Render HTML
    html = render_template(
        "report.html",
        user=user,
        today=today,
        total_goals=total_goals,
        completed_goals=completed_goals,
        total_sub_goals=total_sub_goals,
        weekly_goals=weekly_goals,
        total_tasks=total_tasks,
        active_tasks=active_tasks,
        goals=goals,
        weekly=weekly,
        tasks=tasks
    )

    # Configure wkhtmltopdf
    config = pdfkit.configuration(
        wkhtmltopdf=r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
    )

    # Generate PDF
    pdf = pdfkit.from_string(html, False, configuration=config)

    # Send PDF to browser
    response = make_response(pdf)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = "attachment; filename=study_report.pdf"

    return response





@app.route('/mentor')
def mentor():
    if "user_id" not in session:
        flash("You must log in first!", "error")
        return redirect("/login")

    return render_template("mentor.html")


@app.route ( '/logout')
def logout():
    session.clear()
    return redirect('/')

























































if __name__ == '__main__':
    app.run(debug=True) 
