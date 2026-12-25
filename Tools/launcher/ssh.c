#include <stdio.h>
#include <stdlib.h>
#include <process.h>
#include <windows.h>
int main(int c,char**v){char t[MAX_PATH],f[MAX_PATH+20],q[MAX_PATH+30];GetTempPathA(MAX_PATH,t);sprintf(f,"%sssh%lu.sh",t,GetCurrentProcessId());FILE*o=fopen(f,"wb");fputs(v[c-1],o);fclose(o);sprintf(q,"\"%s\"",f);
intptr_t r=_spawnl(_P_WAIT,"C:\\Program Files\\Git\\bin\\bash.exe","bash",q,NULL);remove(f);return (int)r;}
