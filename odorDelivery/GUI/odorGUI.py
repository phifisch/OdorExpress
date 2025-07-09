import tkinter as tk
from tkinter import filedialog
import tkinter.font as font
import math
import os
from odorDelivery.odorDelivery_Controller.OdorCommander import OdorCommander
from odorDelivery.GUI.sequenceFile_parser import parse_sequence_file

import pdb


class NumberMatcherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Odour Commander")
        # initialise controller to the hardware
        # self.odorCommander = OdorCommander('mock')
        self.odorCommander = OdorCommander()
        self._MFCoutVals = []
        self._MFCcheckPeriod = 500 # ms
        self.construct_gui()

    def construct_gui(self):
         # Font scaling
        self.default_font = font.nametofont("TkDefaultFont")
        self.default_font.configure(size=14)  # Adjust size as needed

        # Configure row and column weights for scaling
        self.root.grid_rowconfigure(0, weight=1)
        # self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_columnconfigure(1, weight=1)
        # Left side: Number matching area
        self.left_frame = tk.Frame(self.root)
        # self.left_frame.pack(side=tk.LEFT, padx=10, pady=10)
        self.left_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        # Configure left frame grid for scaling
        
        self.match_frame = tk.LabelFrame(self.left_frame, text="MFC control")
        self.match_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        # Configure match frame grid for scaling        
        for i in range(4):
            self.match_frame.grid_rowconfigure(i, weight=1)
        for i in range(5): #add extra column for spacing
            self.match_frame.grid_columnconfigure(i, weight=1)

        self.rows = []
        # for i in range(2,4+2):
        for i in range(4):
            # frame = tk.Frame(self.match_frame)
            # frame.pack(pady=5)

            self._MFCoutVals.append(tk.StringVar(value=('1.0' if i<3 else '4.0')))
            self._MFCoutVals[-1].trace_add(['write'], lambda *args, MFCno=i: self._MFCout_spinbox_changed(MFCno)) #kw-argument to capture i value
            self._MFCout_spinbox_changed_afterTimer = None

            # entry_in = tk.Entry(self.match_frame, width=10, font=self.default_font)
            entry_in = tk.Spinbox(self.match_frame, width=10, font=self.default_font, from_=0., to=5., 
                                  increment=0.1, textvariable=self._MFCoutVals[i])
            # entry_in.pack(side=tk.LEFT)
            entry_in.grid(row=i, column=0, padx=15, pady=5, sticky="ew")

            # entry_out = tk.Entry(frame, width=10, state="readonly")
            # entry_out.pack(side=tk.LEFT)
            entry_out = tk.Entry(self.match_frame, state="readonly", font=self.default_font)
            entry_out.grid(row=i, column=1, padx=5, pady=5, sticky="ew")

            # enable_button = tk.Button(self.match_frame, text="Enable", command=lambda row=i: self.enable_MFC(row))
            enable_button = tk.Button(self.match_frame, text="Enable", command=lambda *args, MFCno=i: self.enable_MFC(MFCno))  #kw-argument to capture i value
            # enable_button.pack(side=tk.LEFT)
            enable_button.grid(row=i, column=2, padx=5, pady=5, sticky="ew")

            canvas = tk.Canvas(self.match_frame, width=26, height=26)
            # canvas.pack(side=tk.LEFT)
            canvas.grid(row=i, column=3, padx=5, pady=5)
            circle = canvas.create_oval(2, 2, 24, 24, fill="gray")

            self.rows.append({
                "entry_in": entry_in,
                "entry_out": entry_out,
                "enable_button": enable_button,
                "canvas": canvas,
                "circle": circle,
                "enabled": False,
            })

        # Accuracy Entry
        self.accuracy_frame = tk.Frame(self.left_frame)
        self.accuracy_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        self.accuracy_frame.grid_rowconfigure(0, weight=1)
        self.accuracy_frame.grid_columnconfigure(0, weight=1)
        # self.accuracy_frame.grid_columnconfigure(1, weight=1)
        
        self.accuracy_label = tk.Label(self.accuracy_frame, text="Accuracy:")
        self.accuracy_label.grid(row=0, column=0, sticky="w", padx=5, pady=5)
        
        self.accuracy_pct = tk.StringVar(value='5')
        self.accuracy_pct.trace_add(['write'], self._update_accuracy)
        self.accuracy_entry = tk.Spinbox(self.accuracy_frame, font=self.default_font, from_=0., to=100.,
                                          increment=1., textvariable=self.accuracy_pct)
        self.accuracy_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        #set a defualt value
        # self.accuracy_entry.delete(0,"end")
        # self.accuracy_entry.insert(0, "5") #default value
        # self.accuracy_entry.bind('<KeyRelease>', self._update_accuracy)

        # Right side: File processing area
        self.right_frame = tk.Frame(self.root)
        # self.right_frame.pack(side=tk.RIGHT, padx=10, pady=10)
        self.right_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        
        self.right_frame.grid_rowconfigure(3, weight=1)
        self.right_frame.grid_columnconfigure(0, weight=1)

        self.sequenceComm_label = tk.Label(self.right_frame, text="Sequence file commander" )
        self.sequenceComm_label.grid(row=0,column=0, padx=5, pady=10, sticky='ew')

        self.file_path = ""
        self.file_label = tk.Label(self.right_frame, text="No file selected")
        # self.file_label.pack()
        self.file_label.grid(row=1, column=0, padx=5, pady=5, sticky="ew")

        self.select_button = tk.Button(self.right_frame, text="Select File", command=self.select_file)
        # self.select_button.pack()
        self.select_button.grid(row=2, column=0, padx=5, pady=5, sticky="ew")

        self.run_button = tk.Button(self.right_frame, text="Run File", command=self.run_file)
        # self.run_button.pack()
        self.run_button.grid(row=3, column=0, padx=5, pady=5, sticky="ew")

        self.currComm_label = tk.Label(self.right_frame, text="current command:")
        self.currComm_label.grid(row=4, column=0, padx=5, pady=5, sticky="nsew")
        self.currComm_output_text = tk.Entry(self.right_frame, width=40, state="readonly", font=self.default_font)
        # self.output_text.pack()
        self.currComm_output_text.grid(row=5, column=0, padx=5, pady=5, sticky="nsew")

        self.nextComm_label = tk.Label(self.right_frame, text="next command:")
        self.nextComm_label.grid(row=6, column=0, padx=5, pady=5, sticky="nsew")
        self.nextComm_output_text = tk.Entry(self.right_frame, width=40, state="readonly", font=self.default_font)
        # self.output_text.pack()
        self.nextComm_output_text.grid(row=7, column=0, padx=5, pady=5, sticky="nsew")


    def enable_MFC(self, MFC_index):
        row = self.rows[MFC_index]
        row["enabled"] = not row["enabled"]
        if row["enabled"]:
            row["enable_button"].config(text="Disable")
            # send output command voltage to MFC
            val = row['entry_in'].get()
            # self.odorCommander.setMFC(MFC_index, float(val))
            self._update_MFC_cmdVolt(MFC_index)
            # maybe rather time execution of feedback comparison
            self.root.after(self._MFCcheckPeriod, lambda: self.update_MFC(MFC_index))

        else:
            row["enable_button"].config(text="Enable")
            row["canvas"].itemconfig(row["circle"], fill="gray")
            # send 0 command voltage to MFC
            self.odorCommander.setMFC(MFC_index, 0.)

    def _update_MFC_cmdVolt(self, MFCno):
        val = float( self._MFCoutVals[MFCno].get() )
        # print('reveiced new voltage ',MFCno, val)
        self.odorCommander.setMFC(MFCno, float(val))

    def _MFCout_spinbox_changed(self, MFCno):
        # If a previous timer is running, cancel it
        if self._MFCout_spinbox_changed_afterTimer is not None:
            self.root.after_cancel(self._MFCout_spinbox_changed_afterTimer)
        # Start a new timer
        self._MFCout_spinbox_changed_afterTimer = self.root.after(800, lambda: self._update_MFC_cmdVolt(MFCno))  # 500 milliseconds (0.5 seconds)

    def update_MFC(self, MFC_index):
        row = self.rows[MFC_index]
        if row["enabled"]:
            try:
                in_value = float(row["entry_in"].get())
                # For example, let's just multiply by 2 for the output
                # print('in update_MFC, {MFC_index=}')
                out_value = self.odorCommander.getMFC(MFC_index) # not implemented yet
                if out_value is None:
                    print("no response received from getMFC!")
                    out_value = -1.
                # out_value = in_value * 2
                row["entry_out"].config(state="normal")
                row["entry_out"].delete(0, tk.END)
                row["entry_out"].insert(0, str(out_value))
                row["entry_out"].config(state="readonly")

                # Check if values match with a tolerance
                # print('update_MFC: ', in_value, out_value)
                if math.isclose(in_value, out_value, rel_tol=self.accuracy_rel, abs_tol=0.0):
                    row["canvas"].itemconfig(row["circle"], fill="green")
                else:
                    row["canvas"].itemconfig(row["circle"], fill="red")

            except ValueError:
                # Handle non-numeric input
                row["canvas"].itemconfig(row["circle"], fill="red")
                row["entry_out"].config(state="normal")
                row["entry_out"].delete(0, tk.END)
                row["entry_out"].insert(0, "Error")
                row["entry_out"].config(state="readonly")

        self.root.after(self._MFCcheckPeriod, lambda: self.update_MFC(MFC_index)) #update every X milliseconds

    def _update_accuracy(self, *args):
        self.accuracy_rel = float(self.accuracy_pct.get())/100.
        # print(self.accuracy_rel)

    def select_file(self):
        self.file_path = filedialog.askopenfilename(filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if self.file_path:
            # self.file_label.config(text=self.file_path)
            self.file_label.config(text='\n'.join(os.path.split(self.file_path)))

    def run_file(self):
        if not self.file_path:
            return

        try:
            # with open(self.file_path, "r") as file:
            #     commands = file.readlines()
            pinSets, allRoutines = parse_sequence_file(self.file_path, odoComm=self.odorCommander)

            self.nextComm_output_text.config(state="normal")
            self.currComm_output_text.config(state="normal")
            # self.output_text.delete("1.0", tk.END)

            for nextCommandStr in allRoutines['MAIN']: # runs MAIN while returning the next command
                if nextCommandStr: #could be None or empty string
                    # grab previous "next command", plug in current command
                    nowComm = self.nextComm_output_text.get()
                    self.currComm_output_text.delete(0, tk.END)
                    self.currComm_output_text.insert(0,nowComm)

                    self.nextComm_output_text.delete(0, tk.END)
                    self.nextComm_output_text.insert(0, nextCommandStr)

                    # self.output_text.insert(tk.END, command + "\n")
                    # self.output_text.see(tk.END)
                    self.root.update()  # Update the GUI to show the command

            self.currComm_output_text.config(state="disabled")
            self.nextComm_output_text.config(state="disabled")

        except FileNotFoundError:
            self.currComm_output_text.config(state="normal")
            self.currComm_output_text.delete("1.0", tk.END)
            self.currComm_output_text.insert(tk.END, "File not found.")
            self.currComm_output_text.config(state="disabled")


class OdorGUI():
    def __init__(self):
        self.root = tk.Tk()
        self.app = NumberMatcherApp(self.root)
        self.root.mainloop()




if __name__=='__main__':
    # root = tk.Tk()
    # app = NumberMatcherApp(root)
    # root.mainloop()
    og = OdorGUI()