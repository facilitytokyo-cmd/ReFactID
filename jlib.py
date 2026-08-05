import customtkinter as ctk
import os
import cv2
import json
import hashlib
import time
import urllib.request
import numpy as np
from datetime import datetime
from PIL import Image, ImageTk

from google_auth_oauthlib.flow import InstalledAppFlow

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET")

USER_DATA_FILE = "users.json"
HISTORY_DATA_FILE = "history.json"
CASCADE_FILENAME = "haarcascade_frontalface_default.xml"
LOGO_FILENAME = r"C:\Users\kuga\OneDrive\99\Desktop\ReFactID\logo and icon\logo.png"

TRANSLATIONS = {
    "ja": {
        "window_title": "高精度顔認証システム - ホーム画面",
        "title": "顔認証システム (試験運用版)",
        "auth": "認証開始",
        "register": "＋ 新規登録",
        "setting": "設定",
        "setting_title": "設定画面",
        "lang_label": "言語設定 (Language):",
        "access_label": "アクセシビリティ (読み上げ機能):",
        "access_on": "オン (ON)",
        "access_off": "オフ (OFF)",
        "reset": "設定をリセット",
        "back": "ホームに戻る",
        "login_menu_btn": "アカウントログイン / 新規登録",
        "login_title": "ログイン画面",
        "id_label": "ユーザーID / ID番号:",
        "pass_label": "パスワード:",
        "login_btn": "ログインする",
        "google_login_btn": "G  Googleでログイン",
        "signup_btn": "新規登録はこちら",
        "signup_title": "新規アカウント登録",
        "do_signup_btn": "アカウントを作成する",
        "delete_account": "アカウント削除",
        "delete_history": "履歴データを削除",
        "logout_btn": "ログアウト"
    },
    "en": {
        "window_title": "High-Precision Face Auth - Home",
        "title": "Face Authentication (Beta)",
        "auth": "Start Authentication",
        "register": "+ New Registration",
        "setting": "Settings",
        "setting_title": "Settings",
        "lang_label": "Language:",
        "access_label": "Accessibility (Text-to-Speech):",
        "access_on": "ON",
        "access_off": "OFF",
        "reset": "Reset Settings",
        "back": "Back to Home",
        "login_menu_btn": "Account Login / Sign Up",
        "login_title": "Login",
        "id_label": "User ID:",
        "pass_label": "Password:",
        "login_btn": "Login",
        "google_login_btn": "G  Sign in with Google",
        "signup_btn": "Create New Account",
        "signup_title": "Sign Up",
        "do_signup_btn": "Register Account",
        "delete_account": "Delete Account",
        "delete_history": "Delete History",
        "logout_btn": "Log Out"
    }
}

class FaceAuthApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.current_lang = "ja"
        self.accessibility_enabled = False
        
        self.is_logged_in = False
        self.logged_in_user = ""

        self.title(TRANSLATIONS[self.current_lang]["window_title"])
        self.geometry("900x700")
        
        self.resizable(True, True)
        self.state("zoomed")

        self.face_cascade = None
        self.prepare_cascade_classifier()

        self.cap = None
        self.is_camera_running = False

        self.create_home_widgets()

    def prepare_cascade_classifier(self):
        if not os.path.exists(CASCADE_FILENAME):
            print("顔検出モデルが見つからないため、自動ダウンロードしています...")
            url = "https://raw.githubusercontent.com/opencv/opencv/master/data/haarcascades/haarcascade_frontalface_default.xml"
            try:
                urllib.request.urlretrieve(url, CASCADE_FILENAME)
                print("顔検出モデルのダウンロードに成功しました！")
            except Exception as e:
                print(f"警告: モデルの自動ダウンロードに失敗しました: {e}")

        self.face_cascade = cv2.CascadeClassifier(CASCADE_FILENAME)
        if self.face_cascade.empty():
            try:
                alt_path = cv2.data.haarcascades + CASCADE_FILENAME
                self.face_cascade = cv2.CascadeClassifier(alt_path)
            except Exception:
                pass

        if self.face_cascade.empty():
            print(f"致命的なエラー: 顔検出モデル（{CASCADE_FILENAME}）の読み込みに完全に失敗しました。")

    def t(self, key):
        return TRANSLATIONS.get(self.current_lang, TRANSLATIONS["ja"]).get(key, key)

    def clear_window(self):
        self.stop_camera()
        for widget in self.winfo_children():
            widget.destroy()

    def stop_camera(self):
        self.is_camera_running = False
        if self.cap is not None and self.cap.isOpened():
            self.cap.release()
            self.cap = None

    def load_users(self):
        if not os.path.exists(USER_DATA_FILE):
            return {}
        try:
            with open(USER_DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def save_users(self, users):
        with open(USER_DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=4)

    def load_history(self):
        if not os.path.exists(HISTORY_DATA_FILE):
            return []
        try:
            with open(HISTORY_DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def save_history(self, history):
        with open(HISTORY_DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=4)

    def add_auth_history(self, username):
        if not self.is_logged_in:
            return
        history = self.load_history()
        now_str = datetime.now().strftime("%Y年%m月%d日 %H時%M分%S秒")
        record = {
            "login_account": self.logged_in_user,
            "authenticated_user": username,
            "time": now_str
        }
        history.insert(0, record)
        self.save_history(history)

    def hash_password(self, password):
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def create_home_widgets(self):
        self.clear_window()
        self.title(self.t("window_title"))

        self.title_label = ctk.CTkLabel(
            self, 
            text=self.t("title"), 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.title_label.pack(pady=(40, 15))

        if os.path.exists(LOGO_FILENAME):
            try:
                pil_logo = Image.open(LOGO_FILENAME)
                self.logo_image = ctk.CTkImage(light_image=pil_logo, dark_image=pil_logo, size=(64, 64))
                self.logo_label = ctk.CTkLabel(self, text="", image=self.logo_image)
                self.logo_label.pack(pady=(0, 15))
            except Exception as e:
                print(f"ロゴの読み込みに失敗しました: {e}")

        self.btn_auth = ctk.CTkButton(
            self, 
            text=self.t("auth"), 
            command=self.start_auth_screen,
            width=300, 
            height=50,
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.btn_auth.pack(pady=15)

        self.btn_register = ctk.CTkButton(
            self, 
            text=self.t("register"), 
            command=self.click_register,
            width=300, 
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="green", hover_color="darkgreen"
        )
        self.btn_register.pack(pady=15)

        self.btn_setting = ctk.CTkButton(
            self, 
            text=self.t("setting"), 
            command=self.click_setting,
            width=300, 
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#475569", hover_color="#334155"
        )
        self.btn_setting.pack(pady=15)

    def click_setting(self):
        self.open_setting_window()

    def open_setting_window(self):
        self.clear_window()
        self.title(self.t("setting_title"))

        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.sidebar_frame.pack(side="left", fill="y")

        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.pack(side="right", fill="both", expand=True, padx=40, pady=40)

        sidebar_title = ctk.CTkLabel(self.sidebar_frame, text="設定メニュー", font=ctk.CTkFont(size=18, weight="bold"))
        sidebar_title.pack(pady=(30, 20), padx=20)

        btn_general = ctk.CTkButton(
            self.sidebar_frame, text="一般設定 (General)", command=lambda: self.show_settings_content("general"),
            width=200, height=38, fg_color="transparent", text_color=("black", "white"), hover_color=("gray75", "gray25"),
            font=ctk.CTkFont(size=14)
        )
        btn_general.pack(pady=8, padx=20)

        btn_account_menu = ctk.CTkButton(
            self.sidebar_frame, text="アカウント設定", command=lambda: self.show_settings_content("account"),
            width=200, height=38, fg_color="transparent", text_color=("black", "white"), hover_color=("gray75", "gray25"),
            font=ctk.CTkFont(size=14)
        )
        btn_account_menu.pack(pady=8, padx=20)

        btn_back = ctk.CTkButton(
            self.sidebar_frame, text=self.t("back"), command=self.return_to_home,
            width=200, height=40, fg_color="#64748b", hover_color="#475569",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        btn_back.pack(side="bottom", pady=30, padx=20)

        self.show_settings_content("general")

    def show_settings_content(self, section):
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        if section == "general":
            panel_title = ctk.CTkLabel(self.content_frame, text="一般設定 (General Settings)", font=ctk.CTkFont(size=22, weight="bold"))
            panel_title.pack(anchor="w", pady=(0, 25))

            lang_label = ctk.CTkLabel(self.content_frame, text=self.t("lang_label"), font=ctk.CTkFont(size=14, weight="bold"))
            lang_label.pack(anchor="w", pady=(5, 5))

            self.lang_display_map = {"日本語": "ja", "English": "en"}
            reverse_map = {v: k for k, v in self.lang_display_map.items()}
            self.lang_var = ctk.StringVar(value=reverse_map.get(self.current_lang, "日本語"))
            
            lang_menu = ctk.CTkOptionMenu(
                self.content_frame, values=["日本語", "English"],
                variable=self.lang_var, command=self.change_language, width=320, height=38,
                font=ctk.CTkFont(size=14)
            )
            lang_menu.pack(anchor="w", pady=(0, 25))

            access_label = ctk.CTkLabel(self.content_frame, text=self.t("access_label"), font=ctk.CTkFont(size=14, weight="bold"))
            access_label.pack(anchor="w", pady=(5, 5))

            access_values = [self.t("access_off"), self.t("access_on")]
            current_access_str = self.t("access_on") if self.accessibility_enabled else self.t("access_off")
            
            self.access_var = ctk.StringVar(value=current_access_str)
            access_menu = ctk.CTkOptionMenu(
                self.content_frame, values=access_values, variable=self.access_var,
                command=self.change_accessibility, width=320, height=38,
                font=ctk.CTkFont(size=14)
            )
            access_menu.pack(anchor="w", pady=(0, 30))

            btn_reset = ctk.CTkButton(
                self.content_frame, text=self.t("reset"), command=self.reset_settings,
                width=200, height=38, fg_color="#d97706", hover_color="#b45309",
                font=ctk.CTkFont(size=14, weight="bold")
            )
            btn_reset.pack(anchor="w", pady=10)

        elif section == "account":
            panel_title = ctk.CTkLabel(self.content_frame, text="アカウント管理 (Account Settings)", font=ctk.CTkFont(size=22, weight="bold"))
            panel_title.pack(anchor="w", pady=(0, 20))

            if not self.is_logged_in:
                status_lbl = ctk.CTkLabel(self.content_frame, text="現在ログインしていません", font=ctk.CTkFont(size=14), text_color="gray")
                status_lbl.pack(anchor="w", pady=(0, 15))

                btn_to_login = ctk.CTkButton(
                    self.content_frame, text=self.t("login_menu_btn"),
                    command=self.open_login_window,
                    width=300, height=42,
                    fg_color="#2563eb", hover_color="#1d4ed8",
                    font=ctk.CTkFont(size=14, weight="bold")
                )
                btn_to_login.pack(anchor="w", pady=10)
            else:
                status_lbl = ctk.CTkLabel(
                    self.content_frame,
                    text=f"ログイン中アカウント: {self.logged_in_user}",
                    font=ctk.CTkFont(size=15, weight="bold"),
                    text_color="green"
                )
                status_lbl.pack(anchor="w", pady=(0, 10))

                history_title = ctk.CTkLabel(self.content_frame, text="【 認証履歴一覧 】", font=ctk.CTkFont(size=14, weight="bold"))
                history_title.pack(anchor="w", pady=(5, 5))

                history_box = ctk.CTkTextbox(self.content_frame, width=550, height=180, font=ctk.CTkFont(size=12))
                history_box.pack(anchor="w", pady=(0, 15))
                history_box.configure(state="normal")
                history_box.delete("0.0", "end")

                history_list = self.load_history()
                user_histories = [h for h in history_list if h.get("login_account") == self.logged_in_user]
                if not user_histories:
                    history_box.insert("end", "まだ認証履歴はありません。\n")
                else:
                    for h in user_histories:
                        text_line = f"[{h['time']}]  {h['authenticated_user']} さんが認証成功\n"
                        history_box.insert("end", text_line)
                history_box.configure(state="disabled")

                btn_del_history = ctk.CTkButton(
                    self.content_frame, text=self.t("delete_history"), command=self.delete_history_action,
                    width=250, height=38, fg_color="#475569", hover_color="#334155",
                    font=ctk.CTkFont(size=14)
                )
                btn_del_history.pack(anchor="w", pady=5)

                btn_del_account = ctk.CTkButton(
                    self.content_frame, text=self.t("delete_account"), command=self.delete_account_action,
                    width=250, height=38, fg_color="#dc2626", hover_color="#991b1b",
                    font=ctk.CTkFont(size=14)
                )
                btn_del_account.pack(anchor="w", pady=5)

                btn_logout = ctk.CTkButton(
                    self.content_frame, text=self.t("logout_btn"), command=self.logout_action,
                    width=250, height=38, fg_color="orange", hover_color="darkorange",
                    font=ctk.CTkFont(size=14)
                )
                btn_logout.pack(anchor="w", pady=10)

    def open_login_window(self):
        self.clear_window()
        self.title(self.t("login_title"))

        title_lbl = ctk.CTkLabel(self, text=self.t("login_title"), font=ctk.CTkFont(size=24, weight="bold"))
        title_lbl.pack(pady=30)

        id_lbl = ctk.CTkLabel(self, text=self.t("id_label"), font=ctk.CTkFont(size=14))
        id_lbl.pack(pady=5)
        self.entry_id = ctk.CTkEntry(self, width=320, height=40, placeholder_text="例: user_001", font=ctk.CTkFont(size=14))
        self.entry_id.pack(pady=5)

        pass_lbl = ctk.CTkLabel(self, text=self.t("pass_label"), font=ctk.CTkFont(size=14))
        pass_lbl.pack(pady=5)
        self.entry_pass = ctk.CTkEntry(self, width=320, height=40, show="*", font=ctk.CTkFont(size=14))
        self.entry_pass.pack(pady=5)

        self.login_msg_lbl = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13), text_color="red")
        self.login_msg_lbl.pack(pady=5)

        btn_login = ctk.CTkButton(
            self, text=self.t("login_btn"), command=self.process_login,
            width=320, height=42, fg_color="#2563eb", hover_color="#1d4ed8", font=ctk.CTkFont(size=15, weight="bold")
        )
        btn_login.pack(pady=12)

        btn_google = ctk.CTkButton(
            self, text=self.t("google_login_btn"), command=self.process_google_login,
            width=320, height=42, fg_color="#ea4335", hover_color="#c5221f", font=ctk.CTkFont(size=14, weight="bold")
        )
        btn_google.pack(pady=8)

        btn_to_signup = ctk.CTkButton(
            self, text=self.t("signup_btn"), command=self.open_signup_window,
            width=320, height=38, fg_color="green", hover_color="darkgreen", font=ctk.CTkFont(size=14)
        )
        btn_to_signup.pack(pady=12)

        btn_back = ctk.CTkButton(
            self, text=self.t("back"), command=self.open_setting_window,
            width=220, height=35, fg_color="gray", hover_color="darkgray", font=ctk.CTkFont(size=14)
        )
        btn_back.pack(pady=10)

    def open_signup_window(self):
        self.clear_window()
        self.title(self.t("signup_title"))

        title_lbl = ctk.CTkLabel(self, text=self.t("signup_title"), font=ctk.CTkFont(size=24, weight="bold"))
        title_lbl.pack(pady=30)

        id_lbl = ctk.CTkLabel(self, text="決めるID番号 (ユーザーID):", font=ctk.CTkFont(size=14))
        id_lbl.pack(pady=5)
        self.entry_new_id = ctk.CTkEntry(self, width=320, height=40, placeholder_text="好きなIDを入力", font=ctk.CTkFont(size=14))
        self.entry_new_id.pack(pady=5)

        pass_lbl = ctk.CTkLabel(self, text="パスワード:", font=ctk.CTkFont(size=14))
        pass_lbl.pack(pady=5)
        self.entry_new_pass = ctk.CTkEntry(self, width=320, height=40, show="*", font=ctk.CTkFont(size=14))
        self.entry_new_pass.pack(pady=5)

        self.signup_msg_lbl = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13), text_color="red")
        self.signup_msg_lbl.pack(pady=5)

        btn_create = ctk.CTkButton(
            self, text=self.t("do_signup_btn"), command=self.process_signup,
            width=320, height=42, fg_color="green", hover_color="darkgreen", font=ctk.CTkFont(size=15, weight="bold")
        )
        btn_create.pack(pady=20)

        btn_back = ctk.CTkButton(
            self, text=self.t("back"), command=self.open_login_window,
            width=220, height=35, fg_color="gray", hover_color="darkgray", font=ctk.CTkFont(size=14)
        )
        btn_back.pack(pady=10)

    def process_login(self):
        uid = self.entry_id.get().strip()
        upass = self.entry_pass.get()

        if uid == "" or upass == "":
            self.login_msg_lbl.configure(text="IDとパスワードを入力してください")
            return

        users = self.load_users()
        if uid not in users:
            self.login_msg_lbl.configure(text="このIDは登録されていません")
            return

        hashed_pass = self.hash_password(upass)
        if users[uid]["password"] != hashed_pass:
            self.login_msg_lbl.configure(text="パスワードが間違っています")
            return

        print(f"ログイン成功: ID [{uid}]")
        self.is_logged_in = True
        self.logged_in_user = uid
        self.open_setting_window()

    def process_google_login(self):
        print("Googleログインを起動します...")
        try:
            client_config = {
                "installed": {
                    "client_id": GOOGLE_CLIENT_ID,
                    "client_secret": GOOGLE_CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            }
            flow = InstalledAppFlow.from_client_config(
                client_config,
                scopes=["openid", "https://www.googleapis.com/auth/userinfo.email", "https://www.googleapis.com/auth/userinfo.profile"]
            )
            credentials = flow.run_local_server(port=0)
            print("Googleログイン認証に成功しました！")
            
            req = urllib.request.Request(
                "https://www.googleapis.com/oauth2/v1/userinfo?alt=json",
                headers={"Authorization": f"Bearer {credentials.token}"}
            )
            with urllib.request.urlopen(req) as response:
                user_info = json.loads(response.read().decode("utf-8"))
                email = user_info.get("email", "Google User")

            self.is_logged_in = True
            self.logged_in_user = email
            self.open_setting_window()
        except Exception as e:
            print(f"Googleログインエラー: {e}")

    def process_signup(self):
        new_id = self.entry_new_id.get().strip()
        new_pass = self.entry_new_pass.get()

        if new_id == "" or new_pass == "":
            self.signup_msg_lbl.configure(text="IDとパスワードを入力してください")
            return

        users = self.load_users()
        if new_id in users:
            self.signup_msg_lbl.configure(text="このIDは既に使われています")
            return

        users[new_id] = {
            "password": self.hash_password(new_pass)
        }
        self.save_users(users)

        print(f"新規アカウント作成完了！ ID: [{new_id}]")
        self.is_logged_in = True
        self.logged_in_user = new_id
        self.open_setting_window()

    def logout_action(self):
        print("ログアウトしました")
        self.is_logged_in = False
        self.logged_in_user = ""
        self.open_setting_window()

    def delete_history_action(self):
        if self.is_logged_in:
            history = self.load_history()
            new_history = [h for h in history if h.get("login_account") != self.logged_in_user]
            self.save_history(new_history)
            print("履歴データを削除しました")
            self.show_settings_content("account")

    def delete_account_action(self):
        if self.logged_in_user and not self.logged_in_user.endswith("@gmail.com"):
            users = self.load_users()
            if self.logged_in_user in users:
                del users[self.logged_in_user]
                self.save_users(users)
        print("アカウントを削除しました")
        self.is_logged_in = False
        self.logged_in_user = ""
        self.open_setting_window()

    def change_language(self, selected_value):
        self.current_lang = self.lang_display_map[selected_value]
        self.show_settings_content("general")

    def change_accessibility(self, selected_value):
        self.accessibility_enabled = (selected_value == self.t("access_on"))
        self.show_settings_content("general")

    def reset_settings(self):
        print("設定を初期状態にリセットしました")
        self.current_lang = "ja"
        self.accessibility_enabled = False
        self.show_settings_content("general")

    def start_auth_screen(self):
        self.clear_window()
        self.title("ReFaceScan - 認証中")

        lbl_title = ctk.CTkLabel(self, text="高精度顔認証を実行中...", font=ctk.CTkFont(size=20, weight="bold"))
        lbl_title.pack(pady=10)

        self.video_label = ctk.CTkLabel(self, text="")
        self.video_label.pack(pady=10, expand=True)

        btn_back = ctk.CTkButton(
            self, text="ホームに戻る", command=self.return_to_home,
            width=200, height=40, fg_color="gray", hover_color="darkgray", font=ctk.CTkFont(size=14, weight="bold")
        )
        btn_back.pack(pady=15)

        if self.face_cascade is None or self.face_cascade.empty():
            self.prepare_cascade_classifier()

        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.has_trained_data = False
        self.label_map = {}

        if os.path.exists("dataset") and os.listdir("dataset"):
            faces_data = []
            labels = []
            current_label_id = 0
            
            for filename in os.listdir("dataset"):
                if filename.endswith(".jpg"):
                    parts = filename.split("_")
                    if len(parts) >= 2:
                        name_part = parts[0]
                        if name_part not in self.label_map:
                            self.label_map[current_label_id] = name_part
                            current_label_id += 1
                            
                        target_id = [k for k, v in self.label_map.items() if v == name_part][0]
                        path = os.path.join("dataset", filename)
                        img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
                        if img is not None:
                            img_resized = cv2.resize(img, (200, 200))
                            faces_data.append(img_resized)
                            labels.append(target_id)

            if len(faces_data) > 0:
                self.recognizer.train(faces_data, np.array(labels))
                self.has_trained_data = True

        if not self.has_trained_data:
            print("注意: 登録された顔データがないため、すべて「不明な人物」として検出されます。")

        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                print("エラー: カメラを開けませんでした。")
                return

        self.is_camera_running = True
        self.unknown_display_until = 0
        self.auth_success_lock = False
        self.update_auth_frame()

    def update_auth_frame(self):
        if not self.is_camera_running or self.cap is None or self.auth_success_lock:
            return

        ret, frame = self.cap.read()
        if ret and frame is not None:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            faces = self.face_cascade.detectMultiScale(
                gray, scaleFactor=1.05, minNeighbors=5, minSize=(40, 40)
            )
            
            height, width = frame.shape[:2]
            is_unknown_detected = False
            is_authorized_detected = False
            matched_name = ""
            match_percent = 0.0

            current_time = time.time()

            for (x, y, w, h) in faces:
                face_img = gray[y:y+h, x:x+w]
                if face_img.size == 0:
                    continue
                face_img_resized = cv2.resize(face_img, (200, 200))
                
                if self.has_trained_data:
                    id_, confidence = self.recognizer.predict(face_img_resized)
                    
                    # --- 【修正】信頼度（confidence）を 80 から 55 に厳しくして誤認識を防止 ---
                    if confidence < 55 and id_ in self.label_map:
                        is_authorized_detected = True
                        matched_name = self.label_map[id_]
                        match_percent = round(max(0, 100 - confidence), 1)
                        color = (0, 255, 0)
                        cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
                        cv2.putText(frame, f"{matched_name} ({match_percent}%)", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
                    else:
                        is_unknown_detected = True
                        color = (0, 0, 255)
                        cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
                        cv2.putText(frame, f"Unknown ({round(confidence, 1)})", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
                else:
                    is_unknown_detected = True
                    color = (0, 0, 255)
                    cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
                    cv2.putText(frame, "Unknown", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

            if is_unknown_detected and not is_authorized_detected:
                self.unknown_display_until = current_time + 4.0

            if is_authorized_detected:
                cv2.rectangle(frame, (0, int(height * 0.1)), (width, int(height * 0.22)), (0, 200, 0), -1)
                cv2.putText(frame, f"認証成功：{matched_name} (一致度: {match_percent}%)", 
                            (int(width * 0.08), int(height * 0.17)), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)

                self.add_auth_history(matched_name)
                self.auth_success_lock = True
                
                cv_img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_img = Image.fromarray(cv_img).resize((640, 480))
                imgtk = ImageTk.PhotoImage(image=pil_img)
                self.video_label.imgtk = imgtk
                self.video_label.configure(image=imgtk)

                self.after(5000, lambda: self.show_auth_success_screen(matched_name))
                return

            if current_time < self.unknown_display_until:
                cv2.rectangle(frame, (0, int(height * 0.78)), (width, int(height * 0.90)), (0, 0, 200), -1)
                cv2.putText(frame, "不明な人物：登録されていません (E100)", 
                            (int(width * 0.08), int(height * 0.85)), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)

            cv_img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(cv_img).resize((640, 480))
            imgtk = ImageTk.PhotoImage(image=pil_img)
            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk)

        if self.is_camera_running and not self.auth_success_lock:
            self.after(15, self.update_auth_frame)

    def show_auth_success_screen(self, username):
        self.stop_camera()
        self.clear_window()
        self.title("認証成功")

        check_lbl = ctk.CTkLabel(self, text="✓", font=ctk.CTkFont(size=90, weight="bold"), text_color="green")
        check_lbl.pack(pady=(120, 10))

        greeting_lbl = ctk.CTkLabel(self, text=f"こんにちは {username}さん", font=ctk.CTkFont(size=28, weight="bold"))
        greeting_lbl.pack(pady=20)

        btn_home = ctk.CTkButton(
            self, text="ホームに戻る", command=self.return_to_home,
            width=280, height=45, fg_color="#2563eb", hover_color="#1d4ed8", font=ctk.CTkFont(size=16, weight="bold")
        )
        btn_home.pack(pady=40)

    def click_register(self):
        print("「新規登録」ボタンが押されました：名前入力画面を開きます")
        self.open_register_name_window()

    def open_register_name_window(self):
        self.clear_window()
        self.title("新規ユーザー登録 - 名前入力")

        title_lbl = ctk.CTkLabel(self, text="新規ユーザー登録", font=ctk.CTkFont(size=24, weight="bold"))
        title_lbl.pack(pady=40)

        name_lbl = ctk.CTkLabel(self, text="登録する人の名前を入力してください:", font=ctk.CTkFont(size=14))
        name_lbl.pack(pady=5)

        self.entry_reg_name = ctk.CTkEntry(self, width=320, height=40, placeholder_text="例: たろう", font=ctk.CTkFont(size=14))
        self.entry_reg_name.pack(pady=10)

        self.reg_msg_lbl = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13), text_color="red")
        self.reg_msg_lbl.pack(pady=5)

        btn_next = ctk.CTkButton(
            self, text="次へ（顔撮影へ進む）", command=self.start_face_capture_screen,
            width=320, height=42, fg_color="green", hover_color="darkgreen", font=ctk.CTkFont(size=15, weight="bold")
        )
        btn_next.pack(pady=20)

        btn_back = ctk.CTkButton(
            self, text=self.t("back"), command=self.return_to_home,
            width=220, height=35, fg_color="gray", hover_color="darkgray", font=ctk.CTkFont(size=14)
        )
        btn_back.pack(pady=10)

import os
import cv2
import json
import time
import hashlib
import urllib.request
import numpy as np
from PIL import Image, ImageTk
import customtkinter as ctk
from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow

# jlib.env ファイルを読み込む
load_dotenv("jlib.env")

# 環境変数から取得する
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET")

class FaceAuthApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # ウィンドウの基本設定
        self.title("ReFaceScan")
        self.geometry("850x650")
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        # 状態管理用変数
        self.current_lang = "ja"
        self.accessibility_enabled = False
        self.is_logged_in = False
        self.logged_in_user = ""
        self.setting_active_tab = "general"

        self.cap = None
        self.is_camera_running = False
        self.face_cascade = None
        self.recognizer = None
        self.has_trained_data = False
        self.label_map = {}
        
        self.reg_username = ""
        self.capture_count = 0
        self.capture_start_time = 0
        self.unknown_display_until = 0
        self.auth_success_lock = False

        # 多言語辞書
        self.translations = {
            "ja": {
                "home_title": "ReFaceScan - 顔認証セキュリティ",
                "btn_auth": "顔認証スタート",
                "btn_register": "新規登録（顔登録）",
                "btn_settings": "設定 / アカウント",
                "settings_title": "設定画面",
                "tab_general": "一般設定",
                "tab_account": "アカウント",
                "lang_label": "表示言語:",
                "access_label": "アクセシビリティ:",
                "access_off": "オフ (標準)",
                "access_on": "オン (高コントラスト等)",
                "reset_btn": "設定を初期化",
                "login_prompt": "ログインしていません",
                "login_btn": "ログイン画面へ",
                "google_login_btn": "Googleアカウントでログイン",
                "signup_btn": "新規アカウント作成",
                "logout_btn": "ログアウト",
                "delete_history_btn": "認証履歴を削除",
                "delete_account_btn": "アカウントを削除",
                "back": "戻る",
                "login_title": "ログイン",
                "signup_title": "新規アカウント作成",
                "id_label": "ユーザーID:",
                "pass_label": "パスワード:",
                "do_signup_btn": "登録してログイン"
            },
            "en": {
                "home_title": "ReFaceScan - Facial Authentication",
                "btn_auth": "Start Authentication",
                "btn_register": "Register New Face",
                "btn_settings": "Settings / Account",
                "settings_title": "Settings",
                "tab_general": "General",
                "tab_account": "Account",
                "lang_label": "Language:",
                "access_label": "Accessibility:",
                "access_off": "Off (Standard)",
                "access_on": "On (High Contrast)",
                "reset_btn": "Reset Settings",
                "login_prompt": "Not logged in",
                "login_btn": "Go to Login",
                "google_login_btn": "Login with Google",
                "signup_btn": "Create Account",
                "logout_btn": "Logout",
                "delete_history_btn": "Delete Auth History",
                "delete_account_btn": "Delete Account",
                "back": "Back",
                "login_title": "Login",
                "signup_title": "Create Account",
                "id_label": "User ID:",
                "pass_label": "Password:",
                "do_signup_btn": "Register & Login"
            }
        }

        self.lang_display_map = {"日本語": "ja", "English": "en"}
        self.reverse_lang_map = {"ja": "日本語", "en": "English"}

        # ホーム画面の構築からスタート
        self.create_home_widgets()

    def t(self, key):
        return self.translations.get(self.current_lang, self.translations["ja"]).get(key, key)

    def clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()

    def stop_camera(self):
        self.is_camera_running = False
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def prepare_cascade_classifier(self):
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

    def hash_password(self, password):
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def load_users(self):
        if os.path.exists("users.json"):
            try:
                with open("users.json", "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_users(self, users):
        with open("users.json", "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=4)

    def load_history(self):
        if os.path.exists("history.json"):
            try:
                with open("history.json", "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return []
        return []

    def save_history(self, history):
        with open("history.json", "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=4)

    def add_auth_history(self, username):
        history = self.load_history()
        entry = {
            "username": username,
            "login_account": self.logged_in_user if self.logged_in_user else "guest",
            "time": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        history.append(entry)
        self.save_history(history)

    def create_home_widgets(self):
        self.title(self.t("home_title"))

        title_lbl = ctk.CTkLabel(self, text="ReFaceScan", font=ctk.CTkFont(size=36, weight="bold"))
        title_lbl.pack(pady=(80, 10))

        sub_lbl = ctk.CTkLabel(self, text="高精度顔認証セキュリティシステム", font=ctk.CTkFont(size=16))
        sub_lbl.pack(pady=(0, 50))

        btn_auth = ctk.CTkButton(
            self, text=self.t("btn_auth"), command=self.start_auth_screen,
            width=320, height=50, fg_color="#2563eb", hover_color="#1d4ed8", font=ctk.CTkFont(size=16, weight="bold")
        )
        btn_auth.pack(pady=12)

        btn_reg = ctk.CTkButton(
            self, text=self.t("btn_register"), command=self.click_register,
            width=320, height=50, fg_color="#16a34a", hover_color="#15803d", font=ctk.CTkFont(size=16, weight="bold")
        )
        btn_reg.pack(pady=12)

        btn_set = ctk.CTkButton(
            self, text=self.t("btn_settings"), command=self.open_setting_window,
            width=320, height=50, fg_color="#4b5563", hover_color="#374151", font=ctk.CTkFont(size=16, weight="bold")
        )
        btn_set.pack(pady=12)

    def open_setting_window(self):
        self.clear_window()
        self.title(self.t("settings_title"))

        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # サイドバー
        sidebar = ctk.CTkFrame(main_frame, width=200, corner_radius=10)
        sidebar.pack(side="left", fill="y", padx=(0, 20))

        lbl_side = ctk.CTkLabel(sidebar, text="メニュー", font=ctk.CTkFont(size=18, weight="bold"))
        lbl_side.pack(pady=20, padx=20)

        btn_gen_tab = ctk.CTkButton(
            sidebar, text=self.t("tab_general"), command=lambda: self.show_settings_content("general"),
            width=160, height=35, fg_color="#2563eb" if self.setting_active_tab == "general" else "transparent",
            text_color="white" if self.setting_active_tab == "general" else ctk.ThemeManager.theme["CTkLabel"]["text_color"]
        )
        btn_gen_tab.pack(pady=5, padx=10)

        btn_acc_tab = ctk.CTkButton(
            sidebar, text=self.t("tab_account"), command=lambda: self.show_settings_content("account"),
            width=160, height=35, fg_color="#2563eb" if self.setting_active_tab == "account" else "transparent",
            text_color="white" if self.setting_active_tab == "account" else ctk.ThemeManager.theme["CTkLabel"]["text_color"]
        )
        btn_acc_tab.pack(pady=5, padx=10)

        btn_home = ctk.CTkButton(
            sidebar, text=self.t("back"), command=self.return_to_home,
            width=160, height=35, fg_color="gray", hover_color="darkgray"
        )
        btn_home.pack(side="bottom", pady=20, padx=10)

        # コンテンツエリア
        self.content_frame = ctk.CTkFrame(main_frame, corner_radius=10)
        self.content_frame.pack(side="right", fill="both", expand=True)

        self.show_settings_content(self.setting_active_tab)

    def show_settings_content(self, tab_name):
        self.setting_active_tab = tab_name
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        if tab_name == "general":
            title = ctk.CTkLabel(self.content_frame, text=self.t("tab_general"), font=ctk.CTkFont(size=22, weight="bold"))
            title.pack(anchor="w", padx=30, pady=20)

            # 言語設定
            lang_lbl = ctk.CTkLabel(self.content_frame, text=self.t("lang_label"), font=ctk.CTkFont(size=14))
            lang_lbl.pack(anchor="w", padx=30, pady=(10, 0))

            current_display_lang = self.reverse_lang_map.get(self.current_lang, "日本語")
            lang_menu = ctk.CTkOptionMenu(
                self.content_frame, values=["日本語", "English"],
                command=self.change_language, width=200
            )
            lang_menu.set(current_display_lang)
            lang_menu.pack(anchor="w", padx=30, pady=5)

            # アクセシビリティ設定
            acc_lbl = ctk.CTkLabel(self.content_frame, text=self.t("access_label"), font=ctk.CTkFont(size=14))
            acc_lbl.pack(anchor="w", padx=30, pady=(20, 0))

            acc_status = self.t("access_on") if self.accessibility_enabled else self.t("access_off")
            acc_menu = ctk.CTkOptionMenu(
                self.content_frame, values=[self.t("access_off"), self.t("access_on")],
                command=self.change_accessibility, width=200
            )
            acc_menu.set(acc_status)
            acc_menu.pack(anchor="w", padx=30, pady=5)

            # 初期化ボタン
            btn_reset = ctk.CTkButton(
                self.content_frame, text=self.t("reset_btn"), command=self.reset_settings,
                fg_color="#dc2626", hover_color="#991b1b", width=180
            )
            btn_reset.pack(anchor="w", padx=30, pady=40)

        elif tab_name == "account":
            title = ctk.CTkLabel(self.content_frame, text=self.t("tab_account"), font=ctk.CTkFont(size=22, weight="bold"))
            title.pack(anchor="w", padx=30, pady=20)

            if self.is_logged_in:
                status_text = f"ログイン中: {self.logged_in_user}"
                status_color = "green"
            else:
                status_text = self.t("login_prompt")
                status_color = "gray"

            status_lbl = ctk.CTkLabel(self.content_frame, text=status_text, font=ctk.CTkFont(size=15, weight="bold"), text_color=status_color)
            status_lbl.pack(anchor="w", padx=30, pady=10)

            if not self.is_logged_in:
                btn_login = ctk.CTkButton(
                    self.content_frame, text=self.t("login_btn"), command=self.open_login_window,
                    width=220, height=40, fg_color="#2563eb", hover_color="#1d4ed8"
                )
                btn_login.pack(anchor="w", padx=30, pady=10)
            else:
                btn_logout = ctk.CTkButton(
                    self.content_frame, text=self.t("logout_btn"), command=self.logout_action,
                    width=220, height=40, fg_color="#d97706", hover_color="#b45309"
                )
                btn_logout.pack(anchor="w", padx=30, pady=10)

                btn_del_hist = ctk.CTkButton(
                    self.content_frame, text=self.t("delete_history_btn"), command=self.delete_history_action,
                    width=220, height=40, fg_color="#dc2626", hover_color="#991b1b"
                )
                btn_del_hist.pack(anchor="w", padx=30, pady=10)

                if not self.logged_in_user.endswith("@gmail.com"):
                    btn_del_acc = ctk.CTkButton(
                        self.content_frame, text=self.t("delete_account_btn"), command=self.delete_account_action,
                        width=220, height=40, fg_color="#7f1d1d", hover_color="#450a0a"
                    )
                    btn_del_acc.pack(anchor="w", padx=30, pady=10)

    def open_login_window(self):
        self.clear_window()
        self.title(self.t("login_title"))

        title_lbl = ctk.CTkLabel(self, text=self.t("login_title"), font=ctk.CTkFont(size=24, weight="bold"))
        title_lbl.pack(pady=30)

        id_lbl = ctk.CTkLabel(self, text=self.t("id_label"), font=ctk.CTkFont(size=14))
        id_lbl.pack(pady=5)
        self.entry_id = ctk.CTkEntry(self, width=320, height=40, placeholder_text="例: user_001", font=ctk.CTkFont(size=14))
        self.entry_id.pack(pady=5)

        pass_lbl = ctk.CTkLabel(self, text=self.t("pass_label"), font=ctk.CTkFont(size=14))
        pass_lbl.pack(pady=5)
        self.entry_pass = ctk.CTkEntry(self, width=320, height=40, show="*", font=ctk.CTkFont(size=14))
        self.entry_pass.pack(pady=5)

        self.login_msg_lbl = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13), text_color="red")
        self.login_msg_lbl.pack(pady=5)

        btn_login = ctk.CTkButton(
            self, text=self.t("login_btn"), command=self.process_login,
            width=320, height=42, fg_color="#2563eb", hover_color="#1d4ed8", font=ctk.CTkFont(size=15, weight="bold")
        )
        btn_login.pack(pady=12)

        btn_google = ctk.CTkButton(
            self, text=self.t("google_login_btn"), command=self.process_google_login,
            width=320, height=42, fg_color="#ea4335", hover_color="#c5221f", font=ctk.CTkFont(size=14, weight="bold")
        )
        btn_google.pack(pady=8)

        btn_to_signup = ctk.CTkButton(
            self, text=self.t("signup_btn"), command=self.open_signup_window,
            width=320, height=38, fg_color="green", hover_color="darkgreen", font=ctk.CTkFont(size=14)
        )
        btn_to_signup.pack(pady=12)

        btn_back = ctk.CTkButton(
            self, text=self.t("back"), command=self.open_setting_window,
            width=220, height=35, fg_color="gray", hover_color="darkgray", font=ctk.CTkFont(size=14)
        )
        btn_back.pack(pady=10)

    def open_signup_window(self):
        self.clear_window()
        self.title(self.t("signup_title"))

        title_lbl = ctk.CTkLabel(self, text=self.t("signup_title"), font=ctk.CTkFont(size=24, weight="bold"))
        title_lbl.pack(pady=30)

        id_lbl = ctk.CTkLabel(self, text="決めるID番号 (ユーザーID):", font=ctk.CTkFont(size=14))
        id_lbl.pack(pady=5)
        self.entry_new_id = ctk.CTkEntry(self, width=320, height=40, placeholder_text="好きなIDを入力", font=ctk.CTkFont(size=14))
        self.entry_new_id.pack(pady=5)

        pass_lbl = ctk.CTkLabel(self, text="パスワード:", font=ctk.CTkFont(size=14))
        pass_lbl.pack(pady=5)
        self.entry_new_pass = ctk.CTkEntry(self, width=320, height=40, show="*", font=ctk.CTkFont(size=14))
        self.entry_new_pass.pack(pady=5)

        self.signup_msg_lbl = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13), text_color="red")
        self.signup_msg_lbl.pack(pady=5)

        btn_create = ctk.CTkButton(
            self, text=self.t("do_signup_btn"), command=self.process_signup,
            width=320, height=42, fg_color="green", hover_color="darkgreen", font=ctk.CTkFont(size=15, weight="bold")
        )
        btn_create.pack(pady=20)

        btn_back = ctk.CTkButton(
            self, text=self.t("back"), command=self.open_login_window,
            width=220, height=35, fg_color="gray", hover_color="darkgray", font=ctk.CTkFont(size=14)
        )
        btn_back.pack(pady=10)

    def process_login(self):
        uid = self.entry_id.get().strip()
        upass = self.entry_pass.get()

        if uid == "" or upass == "":
            self.login_msg_lbl.configure(text="IDとパスワードを入力してください")
            return

        users = self.load_users()
        if uid not in users:
            self.login_msg_lbl.configure(text="このIDは登録されていません")
            return

        hashed_pass = self.hash_password(upass)
        if users[uid]["password"] != hashed_pass:
            self.login_msg_lbl.configure(text="パスワードが間違っています")
            return

        print(f"ログイン成功: ID [{uid}]")
        self.is_logged_in = True
        self.logged_in_user = uid
        self.open_setting_window()

    def process_google_login(self):
        print("Googleログインを起動します...")
        try:
            client_config = {
                "installed": {
                    "client_id": GOOGLE_CLIENT_ID,
                    "client_secret": GOOGLE_CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            }
            flow = InstalledAppFlow.from_client_config(
                client_config,
                scopes=["openid", "https://www.googleapis.com/auth/userinfo.email", "https://www.googleapis.com/auth/userinfo.profile"]
            )
            credentials = flow.run_local_server(port=0)
            print("Googleログイン認証に成功しました！")
            
            req = urllib.request.Request(
                "https://www.googleapis.com/oauth2/v1/userinfo?alt=json",
                headers={"Authorization": f"Bearer {credentials.token}"}
            )
            with urllib.request.urlopen(req) as response:
                user_info = json.loads(response.read().decode("utf-8"))
                email = user_info.get("email", "Google User")

            self.is_logged_in = True
            self.logged_in_user = email
            self.open_setting_window()
        except Exception as e:
            print(f"Googleログインエラー: {e}")

    def process_signup(self):
        new_id = self.entry_new_id.get().strip()
        new_pass = self.entry_new_pass.get()

        if new_id == "" or new_pass == "":
            self.signup_msg_lbl.configure(text="IDとパスワードを入力してください")
            return

        users = self.load_users()
        if new_id in users:
            self.signup_msg_lbl.configure(text="このIDは既に使われています")
            return

        users[new_id] = {
            "password": self.hash_password(new_pass)
        }
        self.save_users(users)
        print(f"新規アカウント作成完了！ ID: [{new_id}]")
        self.is_logged_in = True
        self.logged_in_user = new_id
        self.open_setting_window()

    def logout_action(self):
        print("ログアウトしました")
        self.is_logged_in = False
        self.logged_in_user = ""
        self.open_setting_window()

    def delete_history_action(self):
        if self.is_logged_in:
            history = self.load_history()
            new_history = [h for h in history if h.get("login_account") != self.logged_in_user]
            self.save_history(new_history)
            print("履歴データを削除しました")
            self.show_settings_content("account")

    def delete_account_action(self):
        if self.logged_in_user and not self.logged_in_user.endswith("@gmail.com"):
            users = self.load_users()
            if self.logged_in_user in users:
                del users[self.logged_in_user]
                self.save_users(users)
        print("アカウントを削除しました")
        self.is_logged_in = False
        self.logged_in_user = ""
        self.open_setting_window()

    def change_language(self, selected_value):
        self.current_lang = self.lang_display_map[selected_value]
        self.show_settings_content("general")

    def change_accessibility(self, selected_value):
        self.accessibility_enabled = (selected_value == self.t("access_on"))
        self.show_settings_content("general")

    def reset_settings(self):
        print("設定を初期状態にリセットしました")
        self.current_lang = "ja"
        self.accessibility_enabled = False
        self.show_settings_content("general")

    def start_auth_screen(self):
        self.clear_window()
        self.title("ReFaceScan - 認証中")

        lbl_title = ctk.CTkLabel(self, text="高精度顔認証を実行中...", font=ctk.CTkFont(size=20, weight="bold"))
        lbl_title.pack(pady=10)

        self.video_label = ctk.CTkLabel(self, text="")
        self.video_label.pack(pady=10, expand=True)

        btn_back = ctk.CTkButton(
            self, text="ホームに戻る", command=self.return_to_home,
            width=200, height=40, fg_color="gray", hover_color="darkgray", font=ctk.CTkFont(size=14, weight="bold")
        )
        btn_back.pack(pady=15)

        if self.face_cascade is None or self.face_cascade.empty():
            self.prepare_cascade_classifier()

        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.has_trained_data = False
        self.label_map = {}

        if os.path.exists("dataset") and os.listdir("dataset"):
            faces_data = []
            labels = []
            current_label_id = 0
            
            for filename in os.listdir("dataset"):
                if filename.endswith(".jpg"):
                    parts = filename.split("_")
                    if len(parts) >= 2:
                        name_part = parts[0]
                        if name_part not in self.label_map:
                            self.label_map[current_label_id] = name_part
                            current_label_id += 1
                            
                        target_id = [k for k, v in self.label_map.items() if v == name_part][0]
                        path = os.path.join("dataset", filename)
                        img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
                        if img is not None:
                            img_resized = cv2.resize(img, (200, 200))
                            faces_data.append(img_resized)
                            labels.append(target_id)

            if len(faces_data) > 0:
                self.recognizer.train(faces_data, np.array(labels))
                self.has_trained_data = True

        if not self.has_trained_data:
            print("注意: 登録された顔データがないため、すべて「不明な人物」として検出されます。")

        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                print("エラー: カメラを開けませんでした。")
                return

        self.is_camera_running = True
        self.unknown_display_until = 0
        self.auth_success_lock = False
        self.update_auth_frame()

    def update_auth_frame(self):
        if not self.is_camera_running or self.cap is None or self.auth_success_lock:
            return

        ret, frame = self.cap.read()
        if ret and frame is not None:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            faces = self.face_cascade.detectMultiScale(
                gray, scaleFactor=1.05, minNeighbors=5, minSize=(40, 40)
            )
            
            height, width = frame.shape[:2]
            is_unknown_detected = False
            is_authorized_detected = False
            matched_name = ""
            match_percent = 0.0

            current_time = time.time()

            for (x, y, w, h) in faces:
                face_img = gray[y:y+h, x:x+w]
                if face_img.size == 0:
                    continue
                face_img_resized = cv2.resize(face_img, (200, 200))
                
                if self.has_trained_data:
                    id_, confidence = self.recognizer.predict(face_img_resized)
                    
                    if confidence < 55 and id_ in self.label_map:
                        is_authorized_detected = True
                        matched_name = self.label_map[id_]
                        match_percent = round(max(0, 100 - confidence), 1)
                        color = (0, 255, 0)
                        cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
                        cv2.putText(frame, f"{matched_name} ({match_percent}%)", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
                    else:
                        is_unknown_detected = True
                        color = (0, 0, 255)
                        cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
                        cv2.putText(frame, f"Unknown ({round(confidence, 1)})", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
                else:
                    is_unknown_detected = True
                    color = (0, 0, 255)
                    cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
                    cv2.putText(frame, "Unknown", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

            if is_unknown_detected and not is_authorized_detected:
                self.unknown_display_until = current_time + 4.0

            if is_authorized_detected:
                cv2.rectangle(frame, (0, int(height * 0.1)), (width, int(height * 0.22)), (0, 200, 0), -1)
                cv2.putText(frame, f"認証成功：{matched_name} (一致度: {match_percent}%)", 
                            (int(width * 0.08), int(height * 0.17)), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)

                self.add_auth_history(matched_name)
                self.auth_success_lock = True
                
                cv_img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_img = Image.fromarray(cv_img).resize((640, 480))
                imgtk = ImageTk.PhotoImage(image=pil_img)
                self.video_label.imgtk = imgtk
                self.video_label.configure(image=imgtk)

                self.after(5000, lambda: self.show_auth_success_screen(matched_name))
                return

            if current_time < self.unknown_display_until:
                cv2.rectangle(frame, (0, int(height * 0.78)), (width, int(height * 0.90)), (0, 0, 200), -1)
                cv2.putText(frame, "不明な人物：登録されていません (E100)", 
                            (int(width * 0.08), int(height * 0.85)), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)

            cv_img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(cv_img).resize((640, 480))
            imgtk = ImageTk.PhotoImage(image=pil_img)
            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk)

        if self.is_camera_running and not self.auth_success_lock:
            self.after(15, self.update_auth_frame)

    def show_auth_success_screen(self, username):
        self.stop_camera()
        self.clear_window()
        self.title("認証成功")

        check_lbl = ctk.CTkLabel(self, text="✓", font=ctk.CTkFont(size=90, weight="bold"), text_color="green")
        check_lbl.pack(pady=(120, 10))

        greeting_lbl = ctk.CTkLabel(self, text=f"こんにちは {username}さん", font=ctk.CTkFont(size=28, weight="bold"))
        greeting_lbl.pack(pady=20)

        btn_home = ctk.CTkButton(
            self, text="ホームに戻る", command=self.return_to_home,
            width=280, height=45, fg_color="#2563eb", hover_color="#1d4ed8", font=ctk.CTkFont(size=16, weight="bold")
        )
        btn_home.pack(pady=40)

    def click_register(self):
        print("「新規登録」ボタンが押されました：名前入力画面を開きます")
        self.open_register_name_window()

    def open_register_name_window(self):
        self.clear_window()
        self.title("新規ユーザー登録 - 名前入力")

        title_lbl = ctk.CTkLabel(self, text="新規ユーザー登録", font=ctk.CTkFont(size=24, weight="bold"))
        title_lbl.pack(pady=40)

        name_lbl = ctk.CTkLabel(self, text="登録する人の名前を入力してください:", font=ctk.CTkFont(size=14))
        name_lbl.pack(pady=5)

        self.entry_reg_name = ctk.CTkEntry(self, width=320, height=40, placeholder_text="例: たろう", font=ctk.CTkFont(size=14))
        self.entry_reg_name.pack(pady=10)

        self.reg_msg_lbl = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13), text_color="red")
        self.reg_msg_lbl.pack(pady=5)

        btn_next = ctk.CTkButton(
            self, text="次へ（顔撮影へ進む）", command=self.start_face_capture_screen,
            width=320, height=42, fg_color="green", hover_color="darkgreen", font=ctk.CTkFont(size=15, weight="bold")
        )
        btn_next.pack(pady=20)

        btn_back = ctk.CTkButton(
            self, text=self.t("back"), command=self.return_to_home,
            width=220, height=35, fg_color="gray", hover_color="darkgray", font=ctk.CTkFont(size=14)
        )
        btn_back.pack(pady=10)

    def start_face_capture_screen(self):
        self.reg_username = self.entry_reg_name.get().strip()
        if self.reg_username == "":
            self.reg_msg_lbl.configure(text="名前を入力してください")
            return

        if self.face_cascade is None or self.face_cascade.empty():
            self.prepare_cascade_classifier()

        self.clear_window()
        self.title(f"新規ユーザー登録 - 撮影中 ({self.reg_username})")

        lbl_title = ctk.CTkLabel(self, text=f"[{self.reg_username}]さんの顔を枠に合わせてください", font=ctk.CTkFont(size=20, weight="bold"))
        lbl_title.pack(pady=10)

        self.video_label = ctk.CTkLabel(self, text="")
        self.video_label.pack(pady=10, expand=True)

        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                print("エラー: カメラを開けませんでした。")
                return

        os.makedirs("dataset", exist_ok=True)
        self.capture_count = 0
        self.capture_start_time = time.time()
        self.is_camera_running = True
        self.update_capture_frame()

    def update_capture_frame(self):
        if not self.is_camera_running or self.cap is None:
            return

        ret, frame = self.cap.read()
        if ret and frame is not None:
            height, width = frame.shape[:2]

            guide_x1, guide_y1 = int(width * 0.3), int(height * 0.2)
            guide_x2, guide_y2 = int(width * 0.7), int(height * 0.8)
            cv2.rectangle(frame, (guide_x1, guide_y1), (guide_x2, guide_y2), (0, 165, 255), 2)
            cv2.putText(frame, "Align Face Here", (guide_x1, guide_y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            faces = self.face_cascade.detectMultiScale(
                gray, scaleFactor=1.05, minNeighbors=5, minSize=(40, 40)
            )

            for (x, y, w, h) in faces:
                self.capture_count += 1
                face_img = gray[y:y+h, x:x+w]
                if face_img.size == 0:
                    continue
                face_img_resized = cv2.resize(face_img, (200, 200))
                cv2.imwrite(f"dataset/{self.reg_username}_{self.capture_count}.jpg", face_img_resized)
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(frame, f"Registering: {self.reg_username} ({self.capture_count}/80)", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

            elapsed_time = time.time() - self.capture_start_time

            cv_img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(cv_img).resize((640, 480))
            imgtk = ImageTk.PhotoImage(image=pil_img)
            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk)

            if elapsed_time > 8.0 or self.capture_count >= 80:
                self.stop_camera()
                
                if self.capture_count <= 3:
                    print(f"スキャンエラー: キャプチャ数が少なすぎます ({self.capture_count}枚)")
                    self.show_register_error_screen(self.reg_username, self.capture_count)
                else:
                    print(f"[{self.reg_username}]さんの顔登録が完了しました！（{self.capture_count}枚保存）")
                    self.show_register_success_screen(self.reg_username, self.capture_count)
                return

        if self.is_camera_running:
            self.after(15, self.update_capture_frame)

    def show_register_error_screen(self, username, count):
        self.clear_window()
        self.title("新規ユーザー登録 - スキャンエラー")

        title_lbl = ctk.CTkLabel(self, text="スキャンエラー (E201)", font=ctk.CTkFont(size=26, weight="bold"), text_color="red")
        title_lbl.pack(pady=40)

        msg_lbl = ctk.CTkLabel(
            self, 
            text=f"顔のキャプチャに失敗しました（検出枚数: {count}枚）。\n枠内にしっかり顔を合わせてもう一度やり直してください。", 
            font=ctk.CTkFont(size=15),
            justify="center"
        )
        msg_lbl.pack(pady=20)

        btn_retry = ctk.CTkButton(
            self, text="もう一度最初からやり直す", command=self.open_register_name_window,
            width=320, height=45, fg_color="#dc2626", hover_color="#991b1b", font=ctk.CTkFont(size=16, weight="bold")
        )
        btn_retry.pack(pady=20)

        btn_home = ctk.CTkButton(
            self, text="ホームに戻る", command=self.return_to_home,
            width=220, height=35, fg_color="gray", hover_color="darkgray", font=ctk.CTkFont(size=14)
        )
        btn_home.pack(pady=10)

    def show_register_success_screen(self, username, count):
        self.clear_window()
        self.title("新規ユーザー登録 - 成功")

        title_lbl = ctk.CTkLabel(self, text="登録成功！", font=ctk.CTkFont(size=26, weight="bold"), text_color="green")
        title_lbl.pack(pady=40)

        msg_lbl = ctk.CTkLabel(
            self, 
            text=f"「{username}」さんの顔データを正常に登録しました。\n(保存枚数: {count}枚)", 
            font=ctk.CTkFont(size=15),
            justify="center"
        )
        msg_lbl.pack(pady=20)

        btn_finish = ctk.CTkButton(
            self, text="登録完了", command=self.return_to_home,
            width=320, height=45, fg_color="green", hover_color="darkgreen", font=ctk.CTkFont(size=16, weight="bold")
        )
        btn_finish.pack(pady=40)

    def return_to_home(self):
        self.stop_camera()
        self.clear_window()
        self.create_home_widgets()

if __name__ == "__main__":
    app = FaceAuthApp()
    app.mainloop()