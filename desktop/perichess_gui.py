import os, queue, subprocess, sys, threading, json, urllib.request, tempfile, webbrowser
import tkinter as tk
from tkinter import messagebox, ttk
import chess
def app_version():
 try:
  root=getattr(sys,"_MEIPASS",os.path.dirname(os.path.abspath(__file__)))
  with open(os.path.join(root,"version.txt"),encoding="utf-8") as f:return f.read().strip()
 except Exception:return "0.4.0"
APP_VERSION=app_version()
BG="#10131b"; PANEL="#191f2b"; PANEL2="#222a38"; ACCENT="#9b8cff"; TEXT="#f3f4fb"; MUTED="#aab2c5"; LIGHT="#e8e1d2"; DARK="#789078"; HIGHLIGHT="#e9c85b"; DOT="#273c32"
PIECES={chess.WHITE:{chess.KING:"♔",chess.QUEEN:"♕",chess.ROOK:"♖",chess.BISHOP:"♗",chess.KNIGHT:"♘",chess.PAWN:"♙"},chess.BLACK:{chess.KING:"♚",chess.QUEEN:"♛",chess.ROOK:"♜",chess.BISHOP:"♝",chess.KNIGHT:"♞",chess.PAWN:"♟"}}
NAMES={chess.KING:"rey",chess.QUEEN:"dama",chess.ROOK:"torre",chess.BISHOP:"alfil",chess.KNIGHT:"caballo",chess.PAWN:"peón"}
def engine_path():
 root=getattr(sys,"_MEIPASS",os.path.dirname(os.path.abspath(__file__)))
 for p in (os.path.join(root,"perichess.exe"),os.path.join(root,"build","Release","perichess.exe")):
  if os.path.isfile(p): return p
 raise FileNotFoundError("No se encuentra el motor PeriChess incluido en la aplicación.")
def explain(before,move,after,who):
 piece=before.piece_at(move.from_square); dest=chess.square_name(move.to_square); origin=chess.square_name(move.from_square); captured=before.piece_at(move.to_square)
 if before.is_castling(move): msg=f"{who} enroca: el rey queda más seguro y la torre entra en juego."
 elif captured: msg=f"{who} captura una {NAMES[captured.piece_type]} en {dest}."
 elif piece.piece_type==chess.BISHOP and chess.square_rank(move.from_square) in (0,7): msg=f"El alfil se desarrolla muy bien hacia {dest} y gana actividad."
 elif piece.piece_type==chess.KNIGHT and chess.square_rank(move.from_square) in (0,7): msg=f"El caballo sale a {dest}: una buena jugada de desarrollo."
 elif piece.piece_type==chess.PAWN and dest[0] in "cdef" and dest[1] in "456": msg="El peón avanza al centro y ayuda a disputar espacio."
 elif piece.piece_type==chess.QUEEN and len(before.move_stack)<8: msg="La dama entra pronto en juego; vigila que no quede expuesta."
 else: msg=f"El {NAMES[piece.piece_type]} se mueve de {origin} a {dest}."
 if after.is_checkmate(): msg="¡Jaque mate! La partida ha terminado."
 elif after.is_check(): msg+=" Además, das jaque."
 elif after.is_game_over(): msg+=" La posición termina la partida."
 elif after.is_attacked_by(not piece.color,move.to_square) and not after.is_attacked_by(piece.color,move.to_square): msg+=f" Atención: el {NAMES[piece.piece_type]} en {dest} queda atacado y sin defensa."
 return msg
class PeriChessApp:
 def __init__(self,root):
  self.root=root; root.title("PeriChess"); root.geometry("1120x790"); root.minsize(940,700); root.configure(bg=BG)
  self.board=chess.Board(); self.selected=None; self.last_move=None; self.busy=False; self.engine=None; self.log=None; self.log_path=None; self.events=queue.Queue(); self.depth=tk.IntVar(value=4); self.buttons={}
  self._style(); self._ui(); self._start_engine(); root.after(100,self._poll); root.after(1800,self.check_updates); root.protocol("WM_DELETE_WINDOW",self.close)
 def check_updates(self):
  def worker():
   try:
    req=urllib.request.Request("https://api.github.com/repos/alasdeperiquito-sketch/PeriChess/releases/latest",headers={"User-Agent":"PeriChess-Updater","Accept":"application/vnd.github+json"})
    with urllib.request.urlopen(req,timeout=6) as response: release=json.loads(response.read().decode("utf-8"))
    tag=release.get("tag_name","").lstrip("v")
    def numbers(v):
     import re
     return tuple(int(x) for x in re.findall(r"\d+",v)[:3])
    if not tag or numbers(tag)<=numbers(APP_VERSION):return
    asset=next((a for a in release.get("assets",[]) if a.get("name")=="PeriChess-Setup.exe"),None)
    if not asset:return
    self.root.after(0,lambda:self.offer_update(tag,asset["browser_download_url"]))
   except Exception:
    pass
  threading.Thread(target=worker,daemon=True).start()
 def offer_update(self,version,url):
  if messagebox.askyesno("Actualización disponible",f"Hay una nueva versión de PeriChess ({version}).\n\n¿Quieres descargarla e instalarla ahora?"):
   self.status.config(text="Descargando actualización…",fg=ACCENT)
   def install():
    try:
     path=os.path.join(tempfile.gettempdir(),"PeriChess-Setup-update.exe")
     req=urllib.request.Request(url,headers={"User-Agent":"PeriChess-Updater"})
     with urllib.request.urlopen(req,timeout=60) as response,open(path,"wb") as out:
      while True:
       chunk=response.read(1024*256)
       if not chunk:break
       out.write(chunk)
     subprocess.Popen([path,"/SILENT","/SUPPRESSMSGBOXES","/NORESTART","/SP-"],close_fds=True)
     self.root.after(0,self.close)
    except Exception as e:
     err=str(e); self.root.after(0,lambda:messagebox.showerror("Actualización",f"No se pudo instalar automáticamente.\n{err}"))
   threading.Thread(target=install,daemon=True).start()
 def _style(self):
  s=ttk.Style(); s.theme_use("clam"); s.configure("TCombobox",fieldbackground=PANEL2,background=PANEL2,foreground=TEXT,arrowcolor=TEXT); s.map("TCombobox",fieldbackground=[("readonly",PANEL2)],foreground=[("readonly",TEXT)])
  s.configure("TButton",background=PANEL2,foreground=TEXT,borderwidth=0,padding=(12,8),font=("Segoe UI",9,"bold")); s.map("TButton",background=[("active","#343d50")])
 def label(self,parent,text,size=10,color=TEXT,bold=False,bg=PANEL,**kw): return tk.Label(parent,text=text,bg=bg,fg=color,font=("Segoe UI",size,"bold" if bold else "normal"),**kw)
 def _ui(self):
  h=tk.Frame(self.root,bg=BG); h.pack(fill="x",padx=26,pady=(20,15)); logo=tk.Canvas(h,width=46,height=46,bg=BG,highlightthickness=0); logo.pack(side="left",padx=(0,10)); logo.create_oval(2,2,44,44,fill="#27233e",outline=ACCENT,width=2); logo.create_text(23,23,text="♞",font=("Segoe UI Symbol",27,"bold"),fill="#f3f0ff"); self.label(h,"PERICHESS",22,TEXT,True,BG).pack(side="left"); self.label(h,"ANÁLISIS · PARTIDAS",9,ACCENT,True,BG).pack(side="left",padx=18,pady=(9,0))
  self.badge=self.label(h,"● CONECTANDO MOTOR",9,"#e9c85b",True,BG); self.badge.pack(side="right",pady=(9,0))
  bar=tk.Frame(self.root,bg=PANEL,padx=14,pady=11); bar.pack(fill="x",padx=26,pady=(0,16)); self.label(bar,"RIVAL",8,MUTED,True).pack(side="left",padx=(3,8)); self.label(bar,"PeriChess 0.3.0",10,TEXT,True).pack(side="left",padx=(0,20)); self.label(bar,"DIFICULTAD",8,MUTED,True).pack(side="left",padx=(0,8))
  ttk.Combobox(bar,textvariable=self.depth,width=5,values=(1,2,3,4,5,6,7,8),state="readonly").pack(side="left"); ttk.Button(bar,text="＋  Nueva partida",command=self.new_game).pack(side="right",padx=(8,0)); ttk.Button(bar,text="↶  Deshacer",command=self.undo).pack(side="right"); ttk.Button(bar,text="▤  Versiones",command=self.show_engine_history).pack(side="right",padx=(0,8))
  body=tk.Frame(self.root,bg=BG); body.pack(fill="both",expand=True,padx=26,pady=(0,18)); left=tk.Frame(body,bg=BG); left.pack(side="left",fill="both",expand=True)
  boardbox=tk.Frame(left,bg="#30394a",padx=5,pady=5); boardbox.pack(anchor="center")
  for row in range(8):
   boardbox.grid_rowconfigure(row,weight=1,minsize=62); boardbox.grid_columnconfigure(row,weight=1,minsize=62)
   for col in range(8):
    sq=chess.square(col,7-row); color=LIGHT if (row+col)%2==0 else DARK; b=tk.Button(boardbox,text="",relief="flat",bd=0,bg=color,activebackground=color,fg="#202431",font=("Segoe UI Symbol",34),cursor="hand2",command=lambda q=sq:self.click(q)); b.grid(row=row,column=col,sticky="nsew"); self.buttons[sq]=b
  self.board_caption=self.label(left,"BLANCAS · TU TURNO",9,MUTED,True,BG); self.board_caption.pack(pady=(10,0))
  side=tk.Frame(body,bg=PANEL,width=330,padx=18,pady=17); side.pack(side="right",fill="y",padx=(20,0)); side.pack_propagate(False); self.label(side,"COMENTARIO DE JUGADA",9,ACCENT,True).pack(anchor="w")
  self.comment_title=self.label(side,"¡Vamos a jugar!",17,TEXT,True); self.comment_title.pack(anchor="w",pady=(8,4))
  self.comment=tk.Label(side,text="Haz tu primera jugada. PeriChess comentará ideas de desarrollo, centro, seguridad y tácticas sencillas.",bg=PANEL,fg=MUTED,font=("Segoe UI",10),wraplength=285,justify="left",anchor="nw"); self.comment.pack(fill="x",anchor="w",pady=(0,18)); tk.Frame(side,bg="#343b4b",height=1).pack(fill="x",pady=(0,15)); self.label(side,"MOVIMIENTOS",9,ACCENT,True).pack(anchor="w")
  self.moves=tk.Listbox(side,bg="#121722",fg=TEXT,selectbackground="#514b83",relief="flat",highlightthickness=0,font=("Cascadia Mono",10),height=12,activestyle="none"); self.moves.pack(fill="both",expand=True,pady=(9,14)); self.status=self.label(side,"Esperando tu primera jugada",9,MUTED); self.status.pack(anchor="w"); self.refresh()
 def show_engine_history(self):
  win=tk.Toplevel(self.root); win.title("Archivo histórico · PeriChess"); win.geometry("760x650"); win.minsize(650,520); win.configure(bg=BG); win.transient(self.root)
  head=tk.Frame(win,bg=BG); head.pack(fill="x",padx=24,pady=(22,8))
  self.label(head,"ARCHIVO DE MOTORES",19,TEXT,True,BG).pack(anchor="w")
  self.label(head,"La evolución del motor PeriChess · snapshots históricos inmutables",9,MUTED,False,BG).pack(anchor="w",pady=(5,0))
  entries=[
   ("0.3.0","ACTUAL · MOTOR JUGABLE","Búsqueda con iterative deepening, quiescence search y ordenación de movimientos. Mejora la estabilidad de la búsqueda y analiza capturas antes de elegir una jugada.","engines/v0.3.0/main.cpp","dc7bf7d23b9604eb56175b94766ae5d7e2f4b1c9"),
   ("0.2.0","PRIMERA VERSIÓN JUGABLE","Generación de movimientos legales, soporte FEN y búsqueda alpha-beta básica. Primera generación capaz de disputar partidas legales.","engines/v0.2.0/main.cpp","8dc68684e724f2ee7598c63868972f768fc969c5"),
   ("0.1.0","PROTOTIPO UCI · EXPERIMENTAL","Primer prototipo del protocolo UCI. Se conserva por valor histórico, pero todavía no implementaba la generación legal de movimientos y no sirve como rival jugable.","engines/v0.1.0/main.cpp","412614bd7d063e9bb08ea47054eed8d16fa6e7ae")
  ]
  area=tk.Frame(win,bg=BG); area.pack(fill="both",expand=True,padx=24,pady=10)
  for version,status,desc,path,commit in entries:
   card=tk.Frame(area,bg=PANEL,padx=17,pady=14); card.pack(fill="x",pady=7)
   top=tk.Frame(card,bg=PANEL); top.pack(fill="x")
   self.label(top,"PeriChess "+version,15,TEXT,True,PANEL).pack(side="left")
   self.label(top,status,8,ACCENT if version=="0.3.0" else MUTED,True,PANEL).pack(side="right")
   self.label(card,desc,9,MUTED,False,PANEL,wraplength=660,justify="left").pack(anchor="w",pady=(8,10))
   links=tk.Frame(card,bg=PANEL); links.pack(fill="x")
   source="https://github.com/alasdeperiquito-sketch/PeriChess/blob/main/"+path
   commit_url="https://github.com/alasdeperiquito-sketch/PeriChess/commit/"+commit
   tk.Button(links,text="Ver código fuente ↗",command=lambda u=source:webbrowser.open(u),bg=PANEL2,fg=TEXT,activebackground="#343d50",activeforeground=TEXT,relief="flat",bd=0,padx=10,pady=6,cursor="hand2").pack(side="left")
   tk.Button(links,text="Commit original ↗",command=lambda u=commit_url:webbrowser.open(u),bg=PANEL2,fg=MUTED,activebackground="#343d50",activeforeground=TEXT,relief="flat",bd=0,padx=10,pady=6,cursor="hand2").pack(side="left",padx=8)
  foot=tk.Frame(win,bg=BG); foot.pack(fill="x",padx=24,pady=(0,18))
  self.label(foot,"Las versiones archivadas se conservan sin modificar. Las versiones de la aplicación (0.4.x) son distintas de las versiones del motor.",8,MUTED,False,BG,wraplength=700,justify="left").pack(anchor="w")
 def _start_engine(self):
  try:
   path=engine_path(); folder=os.path.join(os.environ.get("LOCALAPPDATA",os.path.expanduser("~")),"PeriChess"); os.makedirs(folder,exist_ok=True); self.log_path=os.path.join(folder,"engine.log"); self.log=open(self.log_path,"a",encoding="utf-8")
   self.engine=subprocess.Popen([path],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.log,text=True,bufsize=1,cwd=os.path.dirname(path),creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
   self.engine.stdin.write("uci\n"); self.engine.stdin.flush()
   while True:
    line=self.engine.stdout.readline()
    if not line: raise RuntimeError("El motor se cerró durante el inicio.")
    if line.strip()=="uciok": break
   self.engine.stdin.write("isready\n"); self.engine.stdin.flush()
   while True:
    line=self.engine.stdout.readline()
    if not line: raise RuntimeError("El motor no respondió.")
    if line.strip()=="readyok": break
   self.badge.config(text="● MOTOR CONECTADO",fg="#79d6a0"); self.status.config(text="Motor listo",fg="#79d6a0"); return True
  except Exception as e:
   self.badge.config(text="● MOTOR DESCONECTADO",fg="#ff8888"); self.status.config(text="No se pudo iniciar el motor",fg="#ff8888"); messagebox.showerror("PeriChess · Motor",f"{e}\n\nRegistro: {self.log_path or 'no disponible'}"); return False
 def refresh(self):
  targets={m.to_square for m in self.board.legal_moves if self.selected is not None and m.from_square==self.selected}
  for sq,b in self.buttons.items():
   row,col=7-chess.square_rank(sq),chess.square_file(sq); color=LIGHT if (row+col)%2==0 else DARK
   if self.last_move and sq in (self.last_move.from_square,self.last_move.to_square): color="#c5bd68" if (row+col)%2==0 else "#9a9b50"
   if sq==self.selected: color=HIGHLIGHT
   p=self.board.piece_at(sq); text=PIECES[p.color][p.piece_type] if p else ""
   if sq in targets and p is None: text="•"; b.config(font=("Segoe UI",28,"bold"),fg="#263b32",relief="flat")
   elif p and p.color: b.config(font=("Segoe UI Symbol",35,"bold"),fg="#8b5e34",relief="flat",highlightthickness=1,highlightbackground="#d9d1c1")
   elif p: b.config(font=("Segoe UI Symbol",35,"bold"),fg="#202431",relief="flat",highlightthickness=1,highlightbackground="#596052")
   else: b.config(font=("Segoe UI Symbol",32),fg="#202431",relief="flat")
   b.config(text=text,bg=color,activebackground=color)
  self.moves.delete(0,tk.END); tmp=chess.Board(); sans=[]
  for m in self.board.move_stack: sans.append(tmp.san(m)); tmp.push(m)
  for i in range(0,len(sans),2): self.moves.insert(tk.END,f"{i//2+1:>2}.  {sans[i]:<9} {sans[i+1] if i+1<len(sans) else ''}")
  self.board_caption.config(text=("BLANCAS" if self.board.turn else "NEGRAS")+(" · PENSANDO…" if self.busy else " · TU TURNO" if self.board.turn else " · PERICHESS"))
  if self.board.is_checkmate(): self.status.config(text="Jaque mate",fg=ACCENT)
  elif self.board.is_stalemate(): self.status.config(text="Tablas por ahogado",fg="#e9c85b")
  elif self.board.is_check(): self.status.config(text="Jaque",fg="#e9c85b")
 def set_comment(self,title,text): self.comment_title.config(text=title); self.comment.config(text=text)
 def click(self,sq):
  if self.busy or self.board.is_game_over() or not self.board.turn:return
  p=self.board.piece_at(sq)
  if self.selected is None:
   if p and p.color:self.selected=sq; self.refresh()
   return
  origin=self.board.piece_at(self.selected)
  if origin is None:self.selected=None; self.refresh(); return
  m=chess.Move(self.selected,sq)
  if origin.piece_type==chess.PAWN and chess.square_rank(sq)==7:m.promotion=chess.QUEEN
  if m in self.board.legal_moves:
   before=self.board.copy(); san=before.san(m); self.board.push(m); self.last_move=m; self.selected=None; self.set_comment("Tu jugada",explain(before,m,self.board,"Has")); self.refresh(); self.status.config(text=f"Has jugado {san}",fg="#79d6a0")
   if not self.board.is_game_over():self.engine_move()
  elif p and p.color:self.selected=sq; self.refresh()
  else:self.selected=None; self.refresh()
 def engine_move(self):
  if not self.engine or self.engine.poll() is not None:
   if not self._start_engine():return
  self.busy=True; self.status.config(text="PeriChess está pensando…",fg=ACCENT); self.refresh(); fen=self.board.fen(); depth=int(self.depth.get())
  def work():
   try:
    self.engine.stdin.write(f"position fen {fen}\ngo depth {depth}\n"); self.engine.stdin.flush()
    while True:
     line=self.engine.stdout.readline()
     if not line:raise RuntimeError("El motor dejó de responder. Consulta engine.log.")
     if line.startswith("bestmove "):self.events.put(("move",line.split()[1]));return
   except Exception as e:self.events.put(("error",str(e)))
  threading.Thread(target=work,daemon=True).start()
 def _poll(self):
  try:
   while True:
    kind,val=self.events.get_nowait(); self.busy=False
    if kind=="move":
     if val and val!="0000":
      m=chess.Move.from_uci(val)
      if m in self.board.legal_moves:
       before=self.board.copy(); self.board.push(m); self.last_move=m; self.set_comment("PeriChess responde",explain(before,m,self.board,"PeriChess")); self.status.config(text="Tu turno",fg="#79d6a0")
      else:self.status.config(text="Jugada del motor no válida",fg="#ff8888"); self.set_comment("Aviso","El motor devolvió un movimiento ilegal.")
     self.refresh()
    else:self.status.config(text="Error del motor",fg="#ff8888"); self.set_comment("Motor desconectado",val); messagebox.showerror("PeriChess",val)
  except queue.Empty:pass
  self.root.after(100,self._poll)
 def new_game(self):
  if self.busy:return
  self.board.reset(); self.selected=None; self.last_move=None; self.set_comment("¡Nueva partida!","Controla el centro, desarrolla tus piezas y protege al rey. ¡A jugar!"); self.status.config(text="Tu turno",fg="#79d6a0"); self.refresh()
 def undo(self):
  if self.busy or not self.board.move_stack:return
  self.board.pop()
  if self.board.move_stack and not self.board.turn:self.board.pop()
  self.selected=None; self.last_move=self.board.peek() if self.board.move_stack else None; self.set_comment("Jugada deshecha","Puedes probar una idea diferente."); self.status.config(text="Jugada deshecha",fg=MUTED); self.refresh()
 def close(self):
  try:
   if self.engine and self.engine.poll() is None:self.engine.stdin.write("quit\n"); self.engine.stdin.flush(); self.engine.wait(timeout=2)
  except Exception:
   if self.engine:self.engine.kill()
  if self.log:
   try:self.log.close()
   except Exception:pass
  self.root.destroy()
if __name__=="__main__":
 root=tk.Tk(); app=PeriChessApp(root); root.mainloop()
