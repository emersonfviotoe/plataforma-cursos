from flask import Flask, render_template, request, redirect, url_for, session, send_file
import json, os
from fpdf import FPDF

app = Flask(__name__)
app.secret_key = "minha_chave_secreta"
UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Carregar cursos e usuários
with open("data/courses.json", "r") as f:
    courses = json.load(f)

if os.path.exists("data/users.json"):
    with open("data/users.json", "r") as f:
        users = json.load(f)
else:
    users = {}

def save_users():
    with open("data/users.json", "w") as f:
        json.dump(users, f)

@app.route("/")
def index():
    return render_template("index.html", courses=courses)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if username in users:
            return "Usuário já existe!"
        users[username] = {"password": password, "progress": {}, "quiz_results": {}}
        save_users()
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if username in users and users[username]["password"] == password:
            session["username"] = username
            return redirect(url_for("dashboard"))
        return "Usuário ou senha incorretos!"
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect(url_for("login"))
    username = session["username"]
    return render_template("dashboard.html", username=username, courses=courses, progress=users[username]["progress"])

@app.route("/course/<course_id>", methods=["GET", "POST"])
def course(course_id):
    if "username" not in session:
        return redirect(url_for("login"))
    username = session["username"]
    course_data = courses.get(course_id)

    # Upload de vídeos
    if request.method == "POST" and "video" in request.files:
        file = request.files["video"]
        file_path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(file_path)
        lesson_id = str(len(course_data["lessons"]) + 1)
        course_data["lessons"][lesson_id] = file.filename
        with open("data/courses.json", "w") as f:
            json.dump(courses, f)

    return render_template("course.html", course=course_data, course_id=course_id, progress=users[username]["progress"])

@app.route("/complete/<course_id>/<lesson_id>")
def complete(course_id, lesson_id):
    username = session["username"]
    users[username]["progress"].setdefault(course_id, []).append(lesson_id)
    save_users()
    return redirect(url_for("course", course_id=course_id))

@app.route("/quiz/<course_id>", methods=["GET", "POST"])
def quiz(course_id):
    if "username" not in session:
        return redirect(url_for("login"))
    username = session["username"]
    course_quiz = courses[course_id].get("quiz", {})
    score = 0

    if request.method == "POST":
        for qid, q in course_quiz.items():
            answer = request.form.get(qid)
            if answer == q["answer"]:
                score += 1
        users[username]["quiz_results"][course_id] = score
        save_users()
        return redirect(url_for("certificate", course_id=course_id))

    return render_template("quiz.html", course_id=course_id, quiz=course_quiz)

@app.route("/certificate/<course_id>")
def certificate(course_id):
    username = session["username"]
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Certificado de Conclusão", ln=True, align="C")
    pdf.ln(10)
    pdf.set_font("Arial", "", 14)
    pdf.cell(0, 10, f"Aluno: {username}", ln=True)
    pdf.cell(0, 10, f"Curso: {courses[course_id]['title']}", ln=True)
    score = users[username]["quiz_results"].get(course_id)
    if score is not None:
        pdf.cell(0, 10, f"Pontuação no Quiz: {score}", ln=True)
    pdf.output("certificate.pdf")
    return send_file("certificate.pdf", as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True)
