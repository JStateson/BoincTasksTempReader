#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#  s_ string, n_ numeric , r_ raw values, h_ header of string under construction,  m_ max value (numeric)
# sudo ./FetchTemps 2 l 0 means 2 nvidia, 1 ati and provide temperature not wattage
# If a 3rd argument is supplied then show usage, not temps

#nvidia-smi -q -d PIDS | grep "GPU 0"
#GPU 00000000:0A:00.0

import time
import socket
import os
import random
import string
import signal
import sys
import math
import subprocess

port=31417
hostname=os.uname()[1]
host=""  # this seems to work better than 127.0.0.1

#change the below if sensors reports a different id for ATI
ATI_KEY="edge:"


nv_decode=[]
bHaveDecode=os.path.isfile("NV_DECODE")
if bHaveDecode :
	with open("NV_DECODE","r") as f:
		for l in f:
			a=l.strip("\n")
			nv_decode.append(a)
#			print(nv_decode)
	f.close

def lookup_nv(id) :
	n=len(nv_decode)
	for i in range (n) :
		j=int(nv_decode[i])
#		print("id: " , id ,"  i: ", i, " r: ", j)
		if int(id) == j :
#			print("id of ", id , " found as ",i)
			return i
	print("software error 2")
	exit(0)

# AC is active
# TC is max temp of cpu
# TG is max temp of gpu (what about nv and at and intel)
# NA is number of ati cards
# NV is number of nvidia cards
strHeader="<TThrottle><HN:" + hostname + ">"
strPrefix= strHeader + "<PV 7.72><AC 0>"  #<TC 22><TG 31>"
# %100 for cpu and gpu
# the nvidia values can fbe found in nvidia-smi if useful
strPCT="<DC 100><DG 100>"

strRND7 = ''.join([random.choice(string.ascii_letters + string.digits) for n in range(7)])
# AA will be marked as inactive, max and min of CPU not neeeded (XC, MC) 
# probably could put average core temp into SC  but not useful and not sure what it is
#   same for SG. 
# found out: SC is the cutoff for cpu and SG is cutoff for gpu
# temps over that are throttled
strENDING="<RS" + strRND7 + "><AA0><SC99><SG99><XC100><MC2><TThrottle>"

# sleep here to avoid problems at exit
time.sleep(10)

mySocket = socket.socket()
mySocket.bind((host,port))
mySocket.listen(1)
conn, addr=mySocket.accept()
#print ("Connection Established: " + str(addr))


# was a count of nvidia boards passed to us?
n_argCNT = len(sys.argv) - 1
n_NV_cnt  = 0
n_ATI_cxnt = 0
n_nv = 0

bUsage= sys.argv[3]=="1"

if n_argCNT != 0 :
	n_NV_cnt = int(sys.argv[1])
	n_ATI_cnt = int(sys.argv[2])
#	print("Expecting NV:", n_NV_cnt)
#	print("Expecting ATI:", n_ATI_cnt)

# see if the driver lost track of any of the NVidia gpus
if n_NV_cnt > 0 :
	HaveProblem = os.popen('nvidia-smi | grep -c  "Reboot the system"').read().rstrip('\n')
	if  HaveProblem != "0" :
		os.popen("/usr/bin/boinccmd --set_gpu_mode never")
		ProblemSystem=os.popen("uname -n").read().rstrip('\n')
		os.popen("./GiveNotification.sh '%s'  'NVidia requested a reboot'" % (HaveProblem))
		n_NV_cnt = 0
		exit(1)   # cannot continue as BT wont asks for temps anymore 


# get CPU info first
r_dev = os.popen("sensors | grep Core").read().splitlines()
s_cpu = ""
n_cpu = 0
m_cpu = 0.0
hdr_out = ""
gpu_temps = ""

for l in r_dev :
	a = l.split("+")
	b = a[1].split(".")
	c = b[0]
	if bUsage :
		c = "0" # use 0 for CPU when doing usage or power
	if float(c) > m_cpu :
		m_cpu = float(c)
	s_cpu = s_cpu + "<CT" + str(n_cpu) + " " + c + ">" 
	n_cpu = n_cpu + 1
hdr_out = "<TC " + "{:4.1f}".format(m_cpu) + ">"
#print("max CPU temp ", m_cpu)
#print("CPU temps ",s_cpu)


s_nv = ""
s_m_nv = ""
s_h_nv = "<NV 0><TG 37>"  # overwritten if NV and  need to be 0 for ATI MUST HAVE A VALUE FOR TG!!
if n_NV_cnt>0 or n_argCNT==0 :
	nv_query = "power.draw" if bUsage else "temperature.gpu"
	try:
		nv_out = subprocess.check_output(
			["nvidia-smi", "--query-gpu=" + nv_query, "--format=csv,noheader,nounits"],
			universal_newlines=True, timeout=15)
		nv_t_unsorted = [s.strip() for s in nv_out.splitlines()]
		n_nv = len(nv_t_unsorted)
		if not n_nv or n_nv != n_NV_cnt:
			raise ValueError("expected {} GPU readings, got {}".format(n_NV_cnt, n_nv))
		nv_vals = [float(s) for s in nv_t_unsorted]
		if not all(math.isfinite(v) for v in nv_vals):
			raise ValueError("non-finite GPU value: " + ", ".join(nv_t_unsorted))
		m_nv = max(nv_vals)
	except (OSError, subprocess.SubprocessError, ValueError) as nv_err:
		print("nvidia-smi " + nv_query + " failed:", nv_err, file=sys.stderr)
		# A nonzero exit stops the polling script. Retry on its next pass.
		sys.exit(0)
	for l in range (n_nv) :
		i_nv = l
		if bHaveDecode :
			i_nv = lookup_nv(l)
		s_nv = s_nv + "<GT" + str(l) + " " + nv_t_unsorted[i_nv] + ">"
	s_m_nv = "<TG " + "{:4.1f}".format(m_nv) + ">"
	s_h_nv = "<NV " + str(n_nv) + ">"
	gpu_temps = s_nv
hdr_out = hdr_out + s_m_nv 


s_ati=""
s_h_ati="<NA 0>"
s_m_ati = ""
#if n_NV_cnt==0 or n_argCNT==0 :
if bUsage:
	r_dev = os.popen('sensors | grep power1').read().splitlines()
else :
	r_dev = os.popen('sensors | grep "hyst "').read().splitlines()
	n_ati = 0
	m_ati = 0
	for l in r_dev :
		if bUsage :
			a = l.split()
			aVal=a[1]
#			print("a:",aVal)
		else :
			a = l.split("+")
#a[0] == edge: for ATI RX570
#and  == temp1: for intel
#			print("key: ",a[0]," ", ATI_KEY)
			if ATI_KEY != a[0].rstrip() :
				continue
			b=a[1].split(".")
			c=b[0].split("[,]")
			aVal=c[0]
		s_ati = s_ati + "<GT" + str(n_ati + n_nv) + " " + aVal + ">"
		if float(aVal) > m_ati :
			m_ati = float(aVal)
		n_ati = n_ati + 1
		if n_ati > 0 :
			s_m_ati = "<TG " + "{:4.1f}".format(m_ati) + ">"
			s_h_ati = "<NA " + str(n_ati) + ">"
			gpu_temps = s_ati
hdr_out = hdr_out + s_m_ati + s_h_nv + s_h_ati

strOUT= strPrefix + hdr_out + strPCT + s_cpu + gpu_temps + strENDING

try :
	data = conn.recv(1024).decode()
#	print("from boinctasks: " + str(data) + " of length " + str(len(data)))
	if not data :
		exit(0)
	conn.send(strOUT.encode())
	while True :   # need to clear "ack" as port can be busy for a few seconds
		data = conn.recv(1024).decode()
#		print("from boinctasks: " + str(data) + " of length " + str(len(data)))
		if not data :
			break
#	print("sent: ",strOUT)
	conn.close
except BaseException as e:
# the e needs to be logged as str(e) to log file once I figure out how to do that
# but I dont seem to get any errors unless I hit ctrl-c a lot
	exit()
