import sqlite3 as sq

database = 'prolancer.db'

def create_table():
    conn=sq.connect(database)
    cur=conn.cursor()
     
    #User Table 
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(50) NOT NULL,
            email VARCHAR(100) NOT NULL UNIQUE,
            password VARCHAR(100) NOT NULL,
            role VARCHAR(20) NOT NULL
        )
    """)

    # Projects Table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title VARCHAR(100) NOT NULL,
        description TEXT NOT NULL,
        budget INTEGER NOT NULL,
        client_id INTEGER NOT NULL,
        FOREIGN KEY (client_id) REFERENCES users(id)
    )
    """)

    # Applications Table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_id INTEGER NOT NULL,
        freelancer_id INTEGER NOT NULL,
        proposal TEXT NOT NULL,
        status VARCHAR(20) DEFAULT 'Pending',
        FOREIGN KEY (project_id) REFERENCES projects(id),
        FOREIGN KEY (freelancer_id) REFERENCES users(id)
    )
    """)
    
    conn.commit()
    conn.close()
    print("Tables created successfully.")

if __name__ == "__main__":
    create_table()