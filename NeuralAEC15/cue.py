import tkinter as tk, threading, subprocess, time, queue, sys

root = tk.Tk()
root.title("Neural AEC 15 | 现场提示")
root.attributes("-topmost", True)
root.geometry("720x225+100+85")
root.configure(bg="#071924")
a = tk.Label(root, font=("Microsoft YaHei UI", 24, "bold"), bg="#071924", fg="#62edcb")
a.pack(pady=20)
b = tk.Label(root, font=("Microsoft YaHei UI", 15), bg="#071924", fg="white")
b.pack()
c = tk.Label(root, font=("Microsoft YaHei UI", 13), bg="#071924", fg="#aac6dc")
c.pack(pady=12)
q = queue.Queue()


def worker():
    p = subprocess.Popen(sys.argv[1:], stdout=subprocess.PIPE, text=True)
    for line in p.stdout:
        print(line, flush=True)
        if line.strip() == "START":
            q.put(("start", time.monotonic()))
    q.put(("done", p.wait()))


start = None


def show():
    global start
    while not q.empty():
        key, val = q.get()
        if key == "done":
            a.config(text="录音结束，谢谢" if not val else "连接中断，已停止")
            b.config(text="")
            c.config(text="")
            root.after(1800, root.destroy)
            return
        start = val
    t = time.monotonic() - start if start else -1
    for end, title, hint in [
        (0, "准备中", "请面向麦克风，暂时保持安静"),
        (11.25, "先保持安静", "听到第一声短提示音后，请开始连续数数"),
        (27, "现在请连续数数", "从一数到三十。音箱说话时也继续，直到提示停止"),
        (36.3, "停止数数，保持安静", "等下一条提示再开口"),
        (38.5, "现在说「请停下来」", "说完这句话后保持安静"),
        (44.3, "请保持安静", "还有一次打断测试"),
        (46.5, "再说一次「请停下来」", "说完后保持安静"),
        (100, "请保持安静", "正在记录尾部同步标记"),
    ]:
        if t < end:
            break
    a.config(text=title)
    b.config(text=hint)
    c.config(text=f"{max(0,t):04.1f} / 50 秒" if t >= 0 else "连接香橙派…")
    root.after(50, show)


threading.Thread(target=worker, daemon=True).start()
root.protocol("WM_DELETE_WINDOW", root.iconify)
show()
root.mainloop()
