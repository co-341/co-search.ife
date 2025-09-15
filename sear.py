import tkinter as tk
import webbrowser
from urllib.request import urlopen, Request
from urllib.parse import quote, unquote
from html.parser import HTMLParser
import datetime
import os

class DuckDuckParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.results = []
        self.in_title = False
        self.in_snippet = False
        self.current_title = ""
        self.current_snippet = ""
        self.current_link = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("class", "").startswith("result__a"):
            href = attrs.get("href", "")
            if "uddg=" in href:
                self.in_title = True
                decoded = unquote(href.split("uddg=")[-1])
                self.current_link = decoded
                self.current_title = ""
                self.current_snippet = ""
        elif tag in ("a", "div", "span") and "result__snippet" in attrs.get("class", ""):
            self.in_snippet = True
            self.current_snippet = ""

    def handle_data(self, data):
        if self.in_title:
            self.current_title += data.strip() + " "
        elif self.in_snippet:
            self.current_snippet += data.strip() + " "

    def handle_endtag(self, tag):
        if tag == "a" and self.in_title:
            self.in_title = False
        if tag in ("a", "div", "span") and self.in_snippet:
            self.in_snippet = False
            if self.current_title and self.current_link:
                self.results.append(
                    (self.current_title.strip(), self.current_snippet.strip(), self.current_link)
                )

def search(event=None):
    q = entry.get().strip()
    if not q or q == placeholder:
        set_status("🔍 Please enter a search term.", "warn")
        show_message("🔍 Please enter a search term.")
        return

    results_box.delete("1.0", tk.END)
    set_status("Searching...", "info")
    url = f"https://html.duckduckgo.com/html/?q={quote(q)}"
    root.config(cursor="watch")
    root.update()
    try:
        req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        resp = urlopen(req).read().decode("utf-8")
        parser = DuckDuckParser()
        parser.feed(resp)

        links.clear()
        if not parser.results:
            set_status("😕 No results found.", "warn")
            show_message("😕 No results found. Try another search term.")
            root.config(cursor="")
            return

        for idx, (title, snippet, link) in enumerate(parser.results[:10], start=1):
            results_box.insert(tk.END, f"{idx}. {title}\n", "title")
            results_box.insert(tk.END, f"   {snippet}\n", "snippet")
            results_box.insert(tk.END, f"   {link}\n\n", "link")
            links.append(link)

        with open("search_history.txt", "a", encoding="utf-8") as f:
            f.write(f"[{datetime.datetime.now()}] {q}\n")

        set_status(f"✅ Showing results for: {q}", "success")
    except Exception as e:
        set_status("⚠️ Error occurred.", "error")
        show_message(f"⚠️ Error: {e}")
    finally:
        root.config(cursor="")

def show_message(msg):
    results_box.delete("1.0", tk.END)
    results_box.insert(tk.END, msg)

def open_link(event):
    index = results_box.index(f"@{event.x},{event.y}")
    line = results_box.get(index + " linestart", index + " lineend").strip()
    if line.startswith("http"):
        webbrowser.open(line)
        set_status("🌐 Opening link...", "info")
    else:
        for offset in range(1, 3):
            try:
                next_line = results_box.get(f"{float(index.split('.')[0])+offset}.0", f"{float(index.split('.')[0])+offset}.end").strip()
                if next_line.startswith("http"):
                    webbrowser.open(next_line)
                    set_status("🌐 Opening link...", "info")
                    break
            except Exception:
                pass

def show_history():
    if not os.path.exists("search_history.txt"):
        set_status("📄 No history yet.", "warn")
        show_message("📄 No history yet.")
        return
    with open("search_history.txt", "r", encoding="utf-8") as f:
        results = f.read()
    show_message("📌 Search History:\n\n" + results)
    set_status("📖 Showing search history.", "info")

def clear_results():
    results_box.delete("1.0", tk.END)
    set_status("Results cleared.", "info")

def on_entry_focus_in(event):
    if entry.get() == placeholder:
        entry.delete(0, tk.END)
        entry.config(fg=style["entry_fg"])
    entry.config(bg=style["entry_focus_bg"], highlightbackground=style["entry_focus_border"], highlightcolor=style["entry_focus_border"], highlightthickness=2)

def on_entry_focus_out(event):
    if not entry.get():
        entry.insert(0, placeholder)
        entry.config(fg="#888")
    entry.config(bg=style["entry_bg"], highlightthickness=0)

def set_status(msg, status_type="info"):
    color = {
        "info": "#00bfff",
        "success": "#00e676",
        "warn": "#ffb300",
        "error": "#ff1744"
    }.get(status_type, "#00bfff")
    status_bar.config(text=msg, fg=color)

# --- UI Setup ---
root = tk.Tk()
root.title("Co-Search!")
root.geometry("800x650")
root.configure(bg="#181c24")

links = []
placeholder = "Type your search here..."
style = dict(
    bg="#181c24",
    fg="#f8f8f2",
    entry_bg="#232936",
    entry_fg="#00ffe7",
    entry_focus_bg="#232936",
    entry_focus_border="#00ffe7",
    button_bg="#232936",
    button_fg="#fff",
    button_hover="#00bfff",
    result_title="#00ccff",
    result_snippet="#bdbdbd",
    result_link="#82aaff"
)

header = tk.Label(root, text="Co-Search!", font=("Arial", 22, "bold"), bg=style["bg"], fg="#00ffe7")
header.pack(pady=(18, 2))

subtitle = tk.Label(root, text="A simple, safe, and fast search tool for everyone.", font=("Arial", 12), bg=style["bg"], fg="#b2ebf2")
subtitle.pack(pady=(0, 12))

entry = tk.Entry(root, font=("Arial", 15), width=48,
                 bg=style["entry_bg"], fg="#888", insertbackground=style["entry_fg"],
                 relief="flat", bd=0)
entry.pack(pady=6, ipady=7)
entry.insert(0, placeholder)
entry.bind("<FocusIn>", on_entry_focus_in)
entry.bind("<FocusOut>", on_entry_focus_out)
entry.bind("<Return>", search)
entry.focus_set()

btn_frame = tk.Frame(root, bg=style["bg"])
btn_frame.pack(pady=8)

def on_btn_enter(e): e.widget.config(bg=style["button_hover"])
def on_btn_leave(e): e.widget.config(bg=style["button_bg"])

btn_search = tk.Button(btn_frame, text="Search", font=("Arial", 12, "bold"), command=search,
                       bg=style["button_bg"], fg=style["button_fg"], width=10, relief="flat", bd=0, cursor="hand2")
btn_search.grid(row=0, column=0, padx=8)
btn_search.bind("<Enter>", on_btn_enter)
btn_search.bind("<Leave>", on_btn_leave)

btn_history = tk.Button(btn_frame, text="History", font=("Arial", 12, "bold"), command=show_history,
                        bg=style["button_bg"], fg=style["button_fg"], width=10, relief="flat", bd=0, cursor="hand2")
btn_history.grid(row=0, column=1, padx=8)
btn_history.bind("<Enter>", on_btn_enter)
btn_history.bind("<Leave>", on_btn_leave)

btn_clear = tk.Button(btn_frame, text="Clear", font=("Arial", 12, "bold"), command=clear_results,
                      bg=style["button_bg"], fg=style["button_fg"], width=10, relief="flat", bd=0, cursor="hand2")
btn_clear.grid(row=0, column=2, padx=8)
btn_clear.bind("<Enter>", on_btn_enter)
btn_clear.bind("<Leave>", on_btn_leave)

# Scrollable results box
scroll_frame = tk.Frame(root, bg=style["bg"])
scroll_frame.pack(padx=18, pady=12, fill=tk.BOTH, expand=True)

scrollbar = tk.Scrollbar(scroll_frame)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

results_box = tk.Text(scroll_frame, font=("Consolas", 12), wrap="word",
                      cursor="arrow", bg=style["entry_bg"], fg=style["fg"],
                      yscrollcommand=scrollbar.set, relief="flat", bd=0, padx=10, pady=8)
results_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

scrollbar.config(command=results_box.yview)

results_box.tag_config("title", foreground=style["result_title"], font=("Arial", 13, "bold"))
results_box.tag_config("snippet", foreground=style["result_snippet"], font=("Arial", 11))
results_box.tag_config("link", foreground=style["result_link"], underline=True)
results_box.bind("<Button-1>", open_link)

# Highlight link lines on hover
def on_mouse_motion(event):
    results_box.tag_remove("hover_link", "1.0", tk.END)
    index = results_box.index(f"@{event.x},{event.y}")
    line = results_box.get(index + " linestart", index + " lineend").strip()
    if line.startswith("http"):
        results_box.tag_add("hover_link", index + " linestart", index + " lineend")
results_box.tag_config("hover_link", background="#232936", foreground="#00ffe7")
results_box.bind("<Motion>", on_mouse_motion)

# Status bar
status_bar = tk.Label(root, text="Welcome to Co-Web!", anchor="w", font=("Arial", 10),
                      bg=style["bg"], fg="#00bfff", relief="flat", bd=0, padx=10)
status_bar.pack(fill=tk.X, side=tk.BOTTOM, ipady=4)

root.mainloop()
