from flask import *
from databaseconfig import getDbConnection
app = Flask(__name__)

app.secret_key ="prolancer_secret_key"

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        un=request.form['username']
        em=request.form['email']
        pw=request.form['password']
        rl=request.form['role']

        conn=getDbConnection()
        cur=conn.cursor()

        cur.execute("select * from users where email=?",(em,))
        existing_user=cur.fetchone()

        if existing_user:
            conn.close()
            flash("Email already registered!", "danger")
            return redirect("/register")
        
        cur.execute("insert into users (username,email,password,role) values (?,?,?,?)",(un,em,pw,rl))
        conn.commit()
        conn.close()
        flash("Registration successful!", "success")
        return redirect("/register")
    
    return render_template('register.html')

    
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        em=request.form['email']
        pw=request.form['password']

        conn=getDbConnection()
        cur=conn.cursor()

        cur.execute("select * from users where email=?",(em,))
        user = cur.fetchone()
        conn.close()

        if user and user[3] == pw:
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['role'] = user[4]
            flash("Login successful!", "success")
            return redirect("/dashboard")
        else:
            flash("Invalid email or password!", "danger")
            return redirect("/login")
        
    return render_template('login.html')  


@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    conn = getDbConnection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
    user = cur.fetchone()

    if session["role"] == "client":
        cur.execute("SELECT COUNT(*) FROM projects WHERE client_id=?", (session['user_id'],))
        total_projects = cur.fetchone()[0]

        cur.execute("""
            SELECT COUNT(*) FROM applications
            JOIN projects ON applications.project_id = projects.id
            WHERE projects.client_id=?
        """, (session['user_id'],))
        total_applications = cur.fetchone()[0]

        cur.execute("""
            SELECT COUNT(*) FROM applications
            JOIN projects ON applications.project_id = projects.id
            WHERE projects.client_id=? AND applications.status='Approved'
        """, (session['user_id'],))
        accepted = cur.fetchone()[0]

        cur.execute("""
            SELECT COUNT(*) FROM applications
            JOIN projects ON applications.project_id = projects.id
            WHERE projects.client_id=? AND applications.status='Pending'
        """, (session['user_id'],))
        pending = cur.fetchone()[0]

        conn.close()
        return render_template("client_dashboard.html",
            username=user[1],
            email=user[2],
            phone=user[5],
            total_projects=total_projects,
            total_applications=total_applications,
            accepted=accepted,
            pending=pending
        )

    elif session["role"] == "freelancer":
        cur.execute("SELECT COUNT(*) FROM applications WHERE freelancer_id=?", (session['user_id'],))
        total_applications = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM applications WHERE freelancer_id=? AND status='Approved'", (session['user_id'],))
        accepted = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM applications WHERE freelancer_id=? AND status='Pending'", (session['user_id'],))
        pending = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM applications WHERE freelancer_id=? AND status='Rejected'", (session['user_id'],))
        rejected = cur.fetchone()[0]

        conn.close()
        return render_template("freelancer_dashboard.html",
            username=user[1],
            email=user[2],
            phone=user[5],
            skills=user[6],
            total_applications=total_applications,
            accepted=accepted,
            pending=pending,
            rejected=rejected
        )
    
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully!", "success")
    return redirect("/login")    

@app.route('/post_project', methods=['GET', 'POST'])  
def post_project():
    if "user_id" not in session:
        return redirect("/login")
    
    if session["role"] != "client":
        return "Access denied. Only clients can post projects."
    
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        budget = request.form['budget']

        conn = getDbConnection()
        cur = conn.cursor()

        cur.execute("insert into projects (title, description, budget, client_id) values (?, ?, ?, ?)",
                    (title, description, budget, session['user_id']))
        
        conn.commit()
        conn.close()

        flash("Project posted successfully!", "success")
        return redirect("/dashboard")
    
    return render_template('post_project.html')

@app.route('/view_projects')
def view_projects():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "freelancer":
        return "Access denied. Only freelancers can view projects."

    conn = getDbConnection()
    cur = conn.cursor()

    cur.execute("""
        SELECT projects.id, projects.title, projects.description,
               projects.budget, users.username,
               CASE WHEN EXISTS (
                   SELECT 1 FROM applications
                   WHERE applications.project_id = projects.id
                   AND applications.status = 'Approved'
               ) THEN 1 ELSE 0 END as is_accepted
        FROM projects
        JOIN users ON projects.client_id = users.id
    """)

    projects = cur.fetchall()
    conn.close()

    return render_template('view_projects.html', projects=projects)

@app.route('/apply/<int:project_id>', methods=['GET', 'POST'])
def apply(project_id):

    # 1️⃣ Check if user is logged in
    if "user_id" not in session:
        return redirect("/login")

    # 2️⃣ Only freelancers can apply
    if session["role"] != "freelancer":
        return "Access denied. Only freelancers can apply projects."

    if request.method == "POST":
        proposal = request.form["proposal"]

        conn = getDbConnection()
        cur = conn.cursor()

        # 3️⃣ Check if freelancer already applied to this project
        cur.execute("""
            SELECT * FROM applications
            WHERE project_id = ? AND freelancer_id = ?
        """, (project_id, session["user_id"]))

        existing_application = cur.fetchone()

        # 4️⃣ If application already exists
        if existing_application:
            conn.close()
            flash("You already applied to this project!", "danger")
            return redirect("/view_projects")

        # 5️⃣ Insert new application
        cur.execute("""
            INSERT INTO applications (project_id, freelancer_id, proposal)
            VALUES (?, ?, ?)
        """, (project_id, session["user_id"], proposal))

        conn.commit()
        conn.close()

        flash("Application Submitted Successfully!", "success")
        return redirect("/view_projects")

    # 6️⃣ If GET request, show apply form
    return render_template("apply.html", project_id=project_id)

@app.route("/view_applications")
def view_applications():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "client":
        return "Access Denied"

    conn = getDbConnection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT applications.id,
               projects.title,
               users.username,
               applications.proposal,
               applications.status,
               users.skills
        FROM applications
        JOIN projects ON applications.project_id = projects.id
        JOIN users ON applications.freelancer_id = users.id
        WHERE projects.client_id = ?
    """, (session["user_id"],))

    applications = cursor.fetchall()
    conn.close()

    return render_template("view_applications.html", applications=applications)

@app.route("/update_status/<int:application_id>/<string:decision>")
def update_status(application_id, decision):
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "client":
        return "Access Denied"

    if decision not in ["Approved", "Rejected"]:
        return "Invalid Action"

    conn = getDbConnection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE applications
        SET status = ?
        WHERE id = ?
    """, (decision, application_id))

    conn.commit()
    conn.close()

    flash("Application status updated!", "success")
    return redirect("/view_applications")

@app.route("/my_applications")
def my_applications():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "freelancer":
        return "Access Denied"

    conn = getDbConnection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT projects.title,
               applications.proposal,
               applications.status,
               clients.email,
               clients.phone_number,
               applications.id
        FROM applications
        JOIN projects ON applications.project_id = projects.id
        JOIN users AS clients ON projects.client_id = clients.id
        WHERE applications.freelancer_id = ?
    """, (session["user_id"],))

    applications = cursor.fetchall()
    conn.close()

    total    = len(applications)
    approved = sum(1 for a in applications if a[2] == 'Approved')
    rejected = sum(1 for a in applications if a[2] == 'Rejected')
    pending  = sum(1 for a in applications if a[2] == 'Pending')

    return render_template("my_applications.html",
        applications=applications,
        total=total,
        approved=approved,
        rejected=rejected,
        pending=pending
    )

@app.route('/update_profile', methods=['POST'])
def update_profile():
    if "user_id" not in session:
        return redirect("/login")

    un = request.form['username']
    em = request.form['email']
    ph = request.form['phone_number']
    sk = request.form.get('skills', '')
    pw = request.form['password']

    conn = getDbConnection()
    cur = conn.cursor()

    if pw:
        cur.execute("""
            UPDATE users
            SET username=?, email=?, phone_number=?, skills=?, password=?
            WHERE id=?
        """, (un, em, ph, sk, pw, session['user_id']))
    else:
        cur.execute("""
            UPDATE users
            SET username=?, email=?, phone_number=?, skills=?
            WHERE id=?
        """, (un, em, ph, sk, session['user_id']))

    conn.commit()
    conn.close()

    session['username'] = un
    flash("Profile updated successfully!", "success")
    return redirect("/dashboard")

@app.route('/my_projects')
def my_projects():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "client":
        return "Access Denied"

    conn = getDbConnection()
    cur = conn.cursor()

    cur.execute("""
        SELECT projects.id, projects.title, projects.description, projects.budget,
               COUNT(applications.id) as total_apps
        FROM projects
        LEFT JOIN applications ON projects.id = applications.project_id
        WHERE projects.client_id = ?
        GROUP BY projects.id
    """, (session['user_id'],))

    projects = cur.fetchall()
    conn.close()

    return render_template('my_projects.html', projects=projects)


@app.route('/delete_project/<int:project_id>')
def delete_project(project_id):
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "client":
        return "Access Denied"

    conn = getDbConnection()
    cur = conn.cursor()

    # Delete applications first then project
    cur.execute("DELETE FROM applications WHERE project_id=?", (project_id,))
    cur.execute("DELETE FROM projects WHERE id=? AND client_id=?", (project_id, session['user_id']))

    conn.commit()
    conn.close()

    flash("Project deleted successfully!", "success")
    return redirect("/my_projects")

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.route('/withdraw/<int:application_id>')
def withdraw(application_id):
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "freelancer":
        return "Access Denied"

    conn = getDbConnection()
    cur = conn.cursor()

    cur.execute("""
        DELETE FROM applications
        WHERE id = ? AND freelancer_id = ? AND status = 'Pending'
    """, (application_id, session['user_id']))

    conn.commit()
    conn.close()

    flash("Application withdrawn successfully!", "success")
    return redirect("/my_applications")



ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin'] = True
            return redirect('/admin/dashboard')
        else:
            flash("Invalid admin credentials!", "danger")
            return redirect('/admin/login')
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin'):
        return redirect('/admin/login')
    conn = getDbConnection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users WHERE role='freelancer'")
    total_freelancers = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM users WHERE role='client'")
    total_clients = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM projects")
    total_projects = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM applications")
    total_applications = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM applications WHERE status='Approved'")
    total_approved = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM applications WHERE status='Pending'")
    total_pending = cur.fetchone()[0]
    conn.close()
    return render_template('admin_dashboard.html',
        total_freelancers=total_freelancers,
        total_clients=total_clients,
        total_projects=total_projects,
        total_applications=total_applications,
        total_approved=total_approved,
        total_pending=total_pending
    )

@app.route('/admin/users')
def admin_users():
    if not session.get('admin'):
        return redirect('/admin/login')
    conn = getDbConnection()
    cur = conn.cursor()
    cur.execute("SELECT id, username, email, role, phone_number, skills FROM users")
    users = cur.fetchall()
    conn.close()
    return render_template('admin_users.html', users=users)

@app.route('/admin/delete_user/<int:user_id>')
def admin_delete_user(user_id):
    if not session.get('admin'):
        return redirect('/admin/login')
    conn = getDbConnection()
    cur = conn.cursor()
    cur.execute("DELETE FROM applications WHERE freelancer_id=?", (user_id,))
    cur.execute("DELETE FROM applications WHERE project_id IN (SELECT id FROM projects WHERE client_id=?)", (user_id,))
    cur.execute("DELETE FROM projects WHERE client_id=?", (user_id,))
    cur.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.commit()
    conn.close()
    flash("User deleted successfully!", "success")
    return redirect('/admin/users')

@app.route('/admin/projects')
def admin_projects():
    if not session.get('admin'):
        return redirect('/admin/login')
    conn = getDbConnection()
    cur = conn.cursor()
    cur.execute("""
        SELECT projects.id, projects.title, projects.description,
               projects.budget, users.username,
               COUNT(applications.id) as total_apps
        FROM projects
        JOIN users ON projects.client_id = users.id
        LEFT JOIN applications ON projects.id = applications.project_id
        GROUP BY projects.id
    """)
    projects = cur.fetchall()
    conn.close()
    return render_template('admin_projects.html', projects=projects)

@app.route('/admin/delete_project/<int:project_id>')
def admin_delete_project(project_id):
    if not session.get('admin'):
        return redirect('/admin/login')
    conn = getDbConnection()
    cur = conn.cursor()
    cur.execute("DELETE FROM applications WHERE project_id=?", (project_id,))
    cur.execute("DELETE FROM projects WHERE id=?", (project_id,))
    conn.commit()
    conn.close()
    flash("Project deleted successfully!", "success")
    return redirect('/admin/projects')

@app.route('/admin/applications')
def admin_applications():
    if not session.get('admin'):
        return redirect('/admin/login')
    conn = getDbConnection()
    cur = conn.cursor()
    cur.execute("""
        SELECT applications.id,
               projects.title,
               users.username,
               applications.proposal,
               applications.status
        FROM applications
        JOIN projects ON applications.project_id = projects.id
        JOIN users ON applications.freelancer_id = users.id
    """)
    applications = cur.fetchall()
    conn.close()
    return render_template('admin_applications.html', applications=applications)

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    flash("Admin logged out!", "success")
    return redirect('/admin/login')



if __name__ == '__main__':
    app.run(debug=True,port=290905)