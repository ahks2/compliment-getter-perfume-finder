import tkinter as tk

DEFAULT_SUBJECT = "بازخورد" #means Compliment


class UI:
    def __init__(self) -> None:
        self.subject = ""


        self.root = tk.Tk()
        self.root.config(padx=20,pady=15,background="black")
        self.root.grid_columnconfigure(1, pad=10)
        self.root.grid_columnconfigure(2, pad=10)
        self.root.grid_rowconfigure(0, pad=30)
        self.root.grid_rowconfigure(1, pad=15)
        self.root.grid_rowconfigure(2, pad=10)
        self.root.grid_rowconfigure(3, pad=10)

        self.root.title("Compliment Getter Perfume Finder!")


        self.img = tk.PhotoImage(file="Media/Perfume.png")
        self.canvas = tk.Canvas(self.root, width=320, height=200,bg="black",highlightthickness=0)
        self.canvas.create_image(160, 100, image=self.img)
        self.canvas.grid(row=0, column=1, columnspan=2)


        subject_str = tk.Label(text="Search For :",bg="black",fg="white",font=("",10,"bold"))
        subject_str.grid(row=1, column=1, sticky=tk.W)
        self.subject_entry = tk.Entry(bg="black",fg="white")
        self.subject_entry.insert(0,DEFAULT_SUBJECT)
        self.subject_entry.grid(row=1, column=2, sticky=tk.EW)

        in_the_comments_str = tk.Label(text="In The Comments",bg="black",fg="white",font=("",10,"bold"))
        in_the_comments_str.grid(row=2, column=1, columnspan=2)


        search_button = tk.Button(text="Search", width=20, command=self.submit,bg="#a67108",font=("",10,"bold"),highlightthickness=0,fg="white")
        search_button.grid(row=3, column=1, columnspan=2)

    def submit(self):
        self.subject = self.subject_entry.get()
        self.root.destroy()

    def start(self):
        self.root.mainloop()
        return self.subject
