using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Data;
using System.Drawing;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.IO;

namespace WindowsFormsApp1
{
    public partial class Form1 : Form
    {
        public Form1()
        {
            InitializeComponent();
        }

        private void button1_Click(object sender, EventArgs e)
        {
           
            OpenFileDialog openfile = new OpenFileDialog();
                openfile.Filter = "BBS 2.5 HD Archive|*.mself";
                if (openfile.ShowDialog() == DialogResult.OK)
                {
                    Repacker(openfile.FileName);
                    MessageBox.Show("Done.", "BBS 2.5 HD Repacker", MessageBoxButtons.OK);
                }

        }
        private void Repacker(string folder)
        {
            FileStream input = new FileStream(folder, FileMode.Open, FileAccess.Read);
            BinaryReader input2 = new BinaryReader(input);
            FileStream index = new FileStream(Path.GetDirectoryName(folder) + "\\index.dat", FileMode.Open, FileAccess.ReadWrite);
            File.Copy(Path.GetDirectoryName(folder) + "\\index.dat", Path.GetDirectoryName(folder) + "\\index.OLD");
            BinaryWriter index2 = new BinaryWriter(index);
            string[] filepath = Directory.GetFiles(Path.GetDirectoryName(folder), "*.sdat");
            FileStream output = new FileStream(Path.GetDirectoryName(folder) + "\\newbbs.mself", FileMode.Create, FileAccess.ReadWrite);
            BinaryReader output2 = new BinaryReader(output);
            long i, j;
            byte bbs, newbbs;
            for (i = 0; i < 0x1790000; i++)
            {
                bbs = input2.ReadByte();
                output.WriteByte(bbs);
            }
            input.Close();
            output.WriteByte(0x00);
            UInt32 offset = 0x64;
            output.Seek(offset, SeekOrigin.Begin);
            byte[] arraypointer = output2.ReadBytes(4);
            Array.Reverse(arraypointer);
            UInt32 pointer = BitConverter.ToUInt32(arraypointer, 0), size, truepointer, indexsize;
            for (i = 0; i < 0x5E15; i++)
            {
                FileStream sdat = new FileStream(filepath[i], FileMode.Open, FileAccess.Read);
                BinaryReader sdat2 = new BinaryReader(sdat);
                size = Convert.ToUInt32(sdat.Length);
                output.Seek(pointer, SeekOrigin.Begin);
                for (j = 0; j < Convert.ToInt64(size); j++)
                {
                    newbbs = sdat2.ReadByte();
                    output.WriteByte(newbbs);
                }
                sdat.Close();
                if ((output.Position % 0x1000) != 0)
                {
                    long pad = output.Position / 0x1000;
                    truepointer = (Convert.ToUInt32(pad) + 1) * 0x1000;
                    for (j = 0; j < Convert.ToInt64(truepointer - Convert.ToUInt32(output.Position)); j++)
                    {
                        output.WriteByte(0x00);
                    }
                }
                else
                    truepointer = pointer + size;
                output.WriteByte(0x00);
                byte[] newarraypointer = BitConverter.GetBytes(pointer);
                Array.Reverse(newarraypointer);
                output.Seek(offset, SeekOrigin.Begin);
                output.Write(newarraypointer, 0, newarraypointer.Length);
                pointer = truepointer;
                offset += 0x40;
                if ((i >= 10475 && i <= 17643) || i == 21401 || i >= 21464)
                {
                    string[] binfile = Path.GetFileName(filepath[i]).Split('.');
                    FileStream bin = new FileStream(Path.GetDirectoryName(filepath[i]) + "\\" + binfile[0] + ".bin", FileMode.Open, FileAccess.Read);
                    BinaryReader bin2 = new BinaryReader(bin);
                    long x = 0, y = 1, z = 1, binsize = bin.Length;
                    while (y > 0 && ((i >= 10475 && i <= 17643)))
                    {
                        if (binsize > ((x + 1) * 8))
                        {
                            x++;
                            byte[] verify = bin2.ReadBytes(4);
                            if (verify[0] == 0x00 && verify[1] == 0x4D && verify[2] == 0x41 && verify[3] == 0x50)
                            {
                                y = 0;
                                z = 0;
                            }
                        }
                        else
                        {
                            y = 0;
                        }
                    }
                    bin.Close();
                    if (z == 0 || i == 21401 || i >= 21464)
                    {
                        index.Seek((0x10 * i) + 8, SeekOrigin.Begin);
                        indexsize = Convert.ToUInt32(binsize - 0x10);
                        byte[] endian = BitConverter.GetBytes(indexsize);
                        Array.Reverse(endian);
                        index2.Write(endian, 0, endian.Length);
                    }
                }
            }
            index.Close();
            byte[] temp = BitConverter.GetBytes(Convert.ToUInt32(output.Length));
            Array.Reverse(temp);
            output.Seek(0x0C, SeekOrigin.Begin);
            output.Write(temp, 0, temp.Length);
            output.Close();
        }
    }
}
