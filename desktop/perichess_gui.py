import os, queue, subprocess, sys, threading, json, urllib.request, tempfile, re, webbrowser
import tkinter as tk
from tkinter import messagebox
import chess

APP_VERSION="0.4.0"
# La versión se genera dentro del paquete durante GitHub Actions.
# Así no dependemos de dónde PyInstaller coloque los archivos de datos.
try:
    from version_info import APP_VERSION
except Exception:
    try:
        roots = [
            getattr(sys, "_MEIPASS", ""),
            os.path.dirname(os.path.abspath(sys.executable)),
            os.path.dirname(os.path.abspath(__file__)),
        ]
        for root in roots:
            if root:
                candidate = os.path.join(root, "version.txt")
                if os.path.isfile(candidate):
                    with open(candidate, encoding="utf-8") as vf:
                        APP_VERSION = vf.read().strip()
                    break
    except Exception:
        pass

CREAM="#eee9dc"; SAGE="#82977d"; DARK="#292d30"; DARK_EDGE="#15191b"; WHITE="#f8f6ef"; WHITE_EDGE="#62635f"
BG="#202522"; LABEL="#596a55"; LABEL_LIGHT="#e8e2d5"
PIECE_NAMES={chess.KING:"rey",chess.QUEEN:"dama",chess.ROOK:"torre",chess.BISHOP:"alfil",chess.KNIGHT:"caballo",chess.PAWN:"peón"}

def engine_path():
    root=getattr(sys,"_MEIPASS",os.path.dirname(os.path.abspath(__file__)))
    for p in (os.path.join(root,"perichess.exe"),os.path.join(root,"build","Release","perichess.exe")):
        if os.path.isfile(p): return p
    raise FileNotFoundError("No se encuentra el motor PeriChess incluido.")

def explain(before,move,after,who):
    piece=before.piece_at(move.from_square); dest=chess.square_name(move.to_square); captured=before.piece_at(move.to_square)
    if before.is_castling(move): msg=f"{who} enroca y pone al rey a salvo."
    elif captured: msg=f"{who} captura una {PIECE_NAMES[captured.piece_type]} en {dest}."
    elif piece.piece_type==chess.BISHOP: msg=f"El alfil se desarrolla hacia {dest}."
    elif piece.piece_type==chess.KNIGHT: msg=f"El caballo gana actividad en {dest}."
    elif piece.piece_type==chess.PAWN: msg="El peón ayuda a controlar el centro."
    else: msg=f"El {PIECE_NAMES[piece.piece_type]} se mueve a {dest}."
    if after.is_checkmate(): return "¡Jaque mate!"
    if after.is_check(): msg+=" Jaque."
    return msg

class PeriChessApp:
    def __init__(self,root):
        self.root=root; self.board=chess.Board(); self.selected=None; self.last_move=None
        self.busy=False; self.engine=None; self.log=None; self.events=queue.Queue(); self.depth=4
        self.closed=False; self.size=720
        root.title("PeriChess"); root.configure(bg=BG); root.geometry("780x780"); root.minsize(420,420)
        root.bind("<Configure>",self.resize); root.bind("<Escape>",lambda e:self.close())
        root.bind("<n>",lambda e:self.new_game()); root.bind("<u>",lambda e:self.undo())
        root.bind("<v>",lambda e:self.show_engine_history())
        for d in range(1,9): root.bind(str(d),lambda e,n=d:setattr(self,"depth",n))
        self.canvas=tk.Canvas(root,bg=BG,highlightthickness=0,cursor="hand2")
        self.canvas.pack(fill="both",expand=True); self.canvas.bind("<Button-1>",self.on_click)
        self.draw()
        root.protocol("WM_DELETE_WINDOW",self.close)
        root.after(40,self._poll)
        # Motor y red arrancan fuera del hilo de interfaz.
        threading.Thread(target=self._start_engine,daemon=True).start()
        root.after(1800,self.check_updates)

    def resize(self,event):
        if event.widget is self.root:
            self.size=max(320,min(event.width,event.height)); self.draw()

    def draw_piece(self,x,y,size,piece):
        white=piece.color==chess.WHITE
        fill=WHITE if white else DARK
        edge=WHITE_EDGE if white else DARK_EDGE
        s=size
        self.canvas.create_oval(x-s*.22,y-s*.34,x+s*.22,y-s*.02,fill=fill,outline=edge,width=max(1,s*.025))
        self.canvas.create_polygon(x-s*.12,y-s*.05,x+s*.12,y-s*.05,x+s*.18,y+s*.27,x-s*.18,y+s*.27,fill=fill,outline=edge,width=max(1,s*.025))
        self.canvas.create_polygon(x-s*.32,y+s*.29,x+s*.32,y+s*.29,x+s*.39,y+s*.39,x-s*.39,y+s*.39,fill=fill,outline=edge,width=max(1,s*.025))
        kind=piece.piece_type
        if kind==chess.KING:
            self.canvas.create_rectangle(x-s*.035,y-s*.52,x+s*.035,y-s*.30,fill=fill,outline=edge,width=max(1,s*.018))
            self.canvas.create_rectangle(x-s*.12,y-s*.46,x+s*.12,y-s*.40,fill=fill,outline=edge,width=max(1,s*.018))
        elif kind==chess.QUEEN:
            self.canvas.create_oval(x-s*.24,y-s*.48,x-s*.12,y-s*.36,fill=fill,outline=edge,width=max(1,s*.018))
            self.canvas.create_oval(x-s*.06,y-s*.54,x+s*.06,y-s*.42,fill=fill,outline=edge,width=max(1,s*.018))
            self.canvas.create_oval(x+s*.12,y-s*.48,x+s*.24,y-s*.36,fill=fill,outline=edge,width=max(1,s*.018))
        elif kind==chess.ROOK:
            self.canvas.create_rectangle(x-s*.23,y-s*.49,x+s*.23,y-s*.28,fill=fill,outline=edge,width=max(1,s*.02))
            for dx in (-.17,0,.17):
                self.canvas.create_rectangle(x+s*(dx-.045),y-s*.56,x+s*(dx+.045),y-s*.43,fill=fill,outline=edge,width=max(1,s*.012))
        elif kind==chess.BISHOP:
            self.canvas.create_polygon(x,y-s*.55,x+s*.19,y-s*.25,x,y-s*.12,x-s*.19,y-s*.25,fill=fill,outline=edge,width=max(1,s*.022))
            self.canvas.create_line(x-s*.06,y-s*.40,x+s*.06,y-s*.27,fill=edge,width=max(1,s*.025))
        elif kind==chess.KNIGHT:
            self.canvas.create_polygon(x-s*.22,y-s*.04,x-s*.18,y-s*.36,x-s*.03,y-s*.53,x+s*.12,y-s*.42,x+s*.23,y-s*.16,x+s*.12,y-s*.03,x-s*.22,y-s*.04,fill=fill,outline=edge,width=max(1,s*.025),smooth=True)
            self.canvas.create_oval(x+s*.06,y-s*.37,x+s*.10,y-s*.33,fill=edge,outline=edge)
        # Small inset highlight gives the flat pieces a clean vector finish.
        self.canvas.create_line(x-s*.23,y+s*.31,x+s*.23,y+s*.31,fill=edge,width=max(1,s*.012))

    def draw(self):
        if not hasattr(self,"canvas"): return
        c=self.canvas; c.delete("all")
        w=max(320,c.winfo_width()); h=max(320,c.winfo_height())
        board_size=min(w,h)*.94; cell=board_size/8; x0=(w-board_size)/2; y0=(h-board_size)/2
        self.board_box=(x0,y0,cell)
        for row in range(8):
            for col in range(8):
                sq=chess.square(col,7-row); x=x0+col*cell; y=y0+row*cell
                light=(row+col)%2==0
                color=CREAM if light else SAGE
                if self.last_move and sq in (self.last_move.from_square,self.last_move.to_square): color="#c6c18a" if light else "#a5a66c"
                if sq==self.selected: color="#d7bd65"
                c.create_rectangle(x,y,x+cell,y+cell,fill=color,outline=color)
                if col==0:
                    c.create_text(x+cell*.09,y+cell*.08,text=str(8-row),anchor="nw",font=("Segoe UI",max(8,int(cell*.12))),fill=LABEL if light else LABEL_LIGHT)
                if row==7:
                    c.create_text(x+cell*.91,y+cell*.91,text="abcdefgh"[col],anchor="se",font=("Segoe UI",max(8,int(cell*.12))),fill=LABEL if light else LABEL_LIGHT)
                p=self.board.piece_at(sq)
                if p: self.draw_piece(x+cell/2,y+cell*.52,cell*.88,p)
                elif self.selected is not None and any(m.from_square==self.selected and m.to_square==sq for m in self.board.legal_moves):
                    c.create_oval(x+cell*.40,y+cell*.40,x+cell*.60,y+cell*.60,fill="#52664f",outline="")
        c.create_rectangle(x0,y0,x0+board_size,y0+board_size,outline="#161b18",width=max(1,int(cell*.025)))

    def on_click(self,event):
        x0,y0,cell=self.board_box; col=int((event.x-x0)//cell); row=int((event.y-y0)//cell)
        if not (0<=row<8 and 0<=col<8) or self.busy or self.board.is_game_over(): return
        sq=chess.square(col,7-row); p=self.board.piece_at(sq)
        if self.selected is None:
            if p and p.color==chess.WHITE: self.selected=sq
            self.draw(); return
        origin=self.board.piece_at(self.selected)
        move=chess.Move(self.selected,sq)
        if origin and origin.piece_type==chess.PAWN and chess.square_rank(sq)==7: move.promotion=chess.QUEEN
        if move in self.board.legal_moves:
            before=self.board.copy(); self.board.push(move); self.last_move=move; self.selected=None; self.draw()
            if not self.board.is_game_over(): self.engine_move()
        elif p and p.color==chess.WHITE: self.selected=sq; self.draw()
        else: self.selected=None; self.draw()

    def _start_engine(self):
        try:
            path=engine_path(); folder=os.path.join(os.environ.get("LOCALAPPDATA",os.path.expanduser("~")),"PeriChess")
            os.makedirs(folder,exist_ok=True); self.log=open(os.path.join(folder,"engine.log"),"a",encoding="utf-8")
            proc=subprocess.Popen([path],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.log,text=True,bufsize=1,cwd=os.path.dirname(path),creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            proc.stdin.write("uci\n"); proc.stdin.flush()
            while True:
                line=proc.stdout.readline()
                if not line: raise RuntimeError("El motor se cerró durante el inicio.")
                if line.strip()=="uciok": break
            proc.stdin.write("isready\n"); proc.stdin.flush()
            while True:
                line=proc.stdout.readline()
                if not line: raise RuntimeError("El motor no respondió.")
                if line.strip()=="readyok": break
            self.engine=proc; self.events.put(("ready",""))
        except Exception as exc: self.events.put(("error",str(exc)))

    def engine_move(self):
        if not self.engine or self.engine.poll() is not None: return
        self.busy=True; self.draw(); fen=self.board.fen(); depth=self.depth
        def work():
            try:
                self.engine.stdin.write(f"position fen {fen}\ngo depth {depth}\n"); self.engine.stdin.flush()
                while True:
                    line=self.engine.stdout.readline()
                    if not line: raise RuntimeError("El motor dejó de responder.")
                    if line.startswith("bestmove "): self.events.put(("move",line.split()[1])); return
            except Exception as exc: self.events.put(("error",str(exc)))
        threading.Thread(target=work,daemon=True).start()

    def _poll(self):
        if self.closed: return
        try:
            while True:
                kind,val=self.events.get_nowait()
                if kind=="move":
                    self.busy=False
                    if val and val!="0000":
                        move=chess.Move.from_uci(val)
                        if move in self.board.legal_moves:
                            self.board.push(move); self.last_move=move
                    self.draw()
                elif kind=="error":
                    self.busy=False
                elif kind=="ready":
                    if not self.board.turn and not self.board.is_game_over(): self.engine_move()
        except queue.Empty: pass
        self.root.after(60,self._poll)

    def new_game(self):
        if self.busy: return
        self.board.reset(); self.selected=None; self.last_move=None; self.draw()

    def undo(self):
        if self.busy or not self.board.move_stack: return
        self.board.pop()
        if self.board.move_stack and not self.board.turn: self.board.pop()
        self.selected=None; self.last_move=self.board.peek() if self.board.move_stack else None; self.draw()

    def show_engine_history(self):
        entries=[
            ("0.3.0","Motor jugable","Iterative deepening, quiescence search y ordenación de movimientos.","https://github.com/alasdeperiquito-sketch/PeriChess/tree/main/engines/v0.3.0"),
            ("0.2.0","Primera versión jugable","Movimientos legales, FEN y búsqueda alpha-beta.","https://github.com/alasdeperiquito-sketch/PeriChess/tree/main/engines/v0.2.0"),
            ("0.1.0","Prototipo UCI","Primera etapa experimental del motor.","https://github.com/alasdeperiquito-sketch/PeriChess/tree/main/engines/v0.1.0")]
        win=tk.Toplevel(self.root); win.title("Versiones de PeriChess"); win.configure(bg=BG); win.geometry("520x390")
        for ver,title,desc,url in entries:
            tk.Label(win,text=f"PeriChess {ver} · {title}",bg=BG,fg=WHITE,font=("Segoe UI",12,"bold")).pack(anchor="w",padx=20,pady=(15,2))
            tk.Label(win,text=desc,bg=BG,fg="#b9c3b6",font=("Segoe UI",9)).pack(anchor="w",padx=20)
            tk.Button(win,text="Ver código fuente",command=lambda u=url:webbrowser.open(u)).pack(anchor="w",padx=20,pady=4)

    def check_updates(self):
        def worker():
            try:
                req=urllib.request.Request("https://api.github.com/repos/alasdeperiquito-sketch/PeriChess/releases/latest",headers={"User-Agent":"PeriChess-Updater","Accept":"application/vnd.github+json"})
                with urllib.request.urlopen(req,timeout=5) as response: release=json.loads(response.read().decode("utf-8"))
                tag=release.get("tag_name","").lstrip("v")
                nums=lambda v:tuple(int(n) for n in re.findall(r"\d+",v)[:3])
                if not tag or nums(tag)<=nums(APP_VERSION): return
                asset=next((a for a in release.get("assets",[]) if a.get("name")=="PeriChess-Setup.exe"),None)
                if asset: self.root.after(0,lambda:self.offer_update(tag,asset["browser_download_url"]))
            except Exception: pass
        threading.Thread(target=worker,daemon=True).start()

    def offer_update(self,version,url):
        if not messagebox.askyesno("Actualización disponible",f"PeriChess {version} está disponible. ¿Instalar ahora?"): return
        def install():
            try:
                path=os.path.join(tempfile.gettempdir(),"PeriChess-Setup-update.exe")
                req=urllib.request.Request(url,headers={"User-Agent":"PeriChess-Updater"})
                with urllib.request.urlopen(req,timeout=60) as response,open(path,"wb") as out:
                    while True:
                        chunk=response.read(262144)
                        if not chunk: break
                        out.write(chunk)
                subprocess.Popen([path,"/SILENT","/SUPPRESSMSGBOXES","/NORESTART","/SP-"],close_fds=True)
                self.root.after(0,self.close)
            except Exception as exc:
                err=str(exc)
                self.root.after(0,lambda:messagebox.showerror("Actualización",err))
        threading.Thread(target=install,daemon=True).start()

    def close(self):
        if self.closed: return
        self.closed=True
        proc=self.engine
        self.root.destroy()
        if proc and proc.poll() is None:
            try: proc.stdin.write("quit\n"); proc.stdin.flush()
            except Exception: pass
            def reap():
                try: proc.wait(timeout=0.5)
                except Exception:
                    try: proc.kill()
                    except Exception: pass
                if self.log:
                    try: self.log.close()
                    except Exception: pass
            threading.Thread(target=reap,daemon=True).start()
        elif self.log:
            try: self.log.close()
            except Exception: pass

if __name__=="__main__":
    root=tk.Tk(); app=PeriChessApp(root); root.mainloop()
