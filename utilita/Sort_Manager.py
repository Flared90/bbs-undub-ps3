import os
from tkinter import filedialog

# Cartella con i file estratti e file "order" creato durante l'estrazione
print('Seleziona la cartella')
directory_work = filedialog.askdirectory(title='Choice Directory')
print('Seleziona il file "order"')
order_file = filedialog.askopenfilename(title='Choice Order File', filetypes=[('text file', '.txt')])
directory = os.getcwd()

# Cartella di destinazione
if not os.path.exists('renamed'):
    os.makedirs('renamed')

# Numero progressivo, una cifra per posizione
p_n = [0, 0, 0, 0, 0, 1]

order = []
with open(order_file, 'r') as o_f:
    o_f = o_f.readlines()
    for line in o_f:
        if 'Decrypting file...' in line:
            continue
        if line == '\n':
            continue

        temp_list = line.split('/')
        order.append(temp_list[1].strip('\n'))

# Rinomina seguendo l'ordine dell'archivio
for i, file in enumerate(order):
    os.rename(directory_work + '\\' + order[i],
              directory + '\\renamed\\' + str(p_n[0]) + str(p_n[1]) + str(p_n[2]) + str(p_n[3]) + str(p_n[4]) + str(p_n[5]) + '_' + order[i])
    p_n[5] += 1
    value = 5
    while value != 0:
        if p_n[value] == 10:
            p_n[value] = 0
            p_n[value - 1] += 1
        value -= 1
