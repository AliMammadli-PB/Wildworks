// Wildworks launcher for Windows: brings the game up to date, then starts it. Same protocol as Wildworks.sh:
// <base>/manifest.txt is "version X" then "sha256 mode path" per file; each file is at <base>/objects/<sha256>.
// Run under the name Wildworks-Setup.exe it first installs itself to %LOCALAPPDATA%\Programs\Wildworks and makes shortcuts.
// Build: cl /O1 /MT launcher.c /Fe:WildworksLauncher.exe wininet.lib bcrypt.lib ole32.lib shell32.lib uuid.lib
// Check: WildworksLauncher.exe --selftest
// ponytail: the launcher does not update itself, files dropped from a newer version stay on disk, and there is
// no uninstaller (delete the folder and the two shortcuts); add those when the game leaves testing.
#define COBJMACROS
#define _CRT_SECURE_NO_WARNINGS
#include <windows.h>
#include <shlobj.h>
#include <wininet.h>
#include <bcrypt.h>
#include <stdio.h>
#include <string.h>

static const char* Base = "https://playmint.tr/game/builds/windows";
static HINTERNET Net;

static int Sha256(const char* path, char out[65])
{
	out[0] = 0;
	HANDLE f = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, 0, OPEN_EXISTING, FILE_FLAG_SEQUENTIAL_SCAN, 0);
	if (f == INVALID_HANDLE_VALUE) return 0;
	BCRYPT_ALG_HANDLE alg; BCRYPT_HASH_HANDLE hash; unsigned char digest[32]; static char buf[1 << 20]; DWORD n;
	BCryptOpenAlgorithmProvider(&alg, BCRYPT_SHA256_ALGORITHM, 0, 0);
	BCryptCreateHash(alg, &hash, 0, 0, 0, 0, 0);
	while (ReadFile(f, buf, sizeof buf, &n, 0) && n) BCryptHashData(hash, (PUCHAR)buf, n, 0);
	BCryptFinishHash(hash, digest, 32, 0);
	BCryptDestroyHash(hash); BCryptCloseAlgorithmProvider(alg, 0); CloseHandle(f);
	for (int i = 0; i < 32; ++i) sprintf(out + i * 2, "%02x", digest[i]);
	return 1;
}

// Only paths that stay inside the install folder.
static int SafePath(const char* p)
{
	return p[0] && p[0] != '/' && p[0] != '\\' && !strstr(p, "..") && !strchr(p, ':');
}

static void MakeDirsFor(char* path)
{
	for (char* s = path; *s; ++s)
		if (*s == '\\') { *s = 0; CreateDirectoryA(path, 0); *s = '\\'; }
}

static int Download(const char* url, const char* to, const char* label)
{
	if (!_strnicmp(url, "file://", 7)) return CopyFileA(url + 7, to, FALSE); // local folder, for testing
	HINTERNET h = InternetOpenUrlA(Net, url, 0, 0, INTERNET_FLAG_RELOAD | INTERNET_FLAG_NO_CACHE_WRITE | INTERNET_FLAG_SECURE, 0);
	if (!h) return 0;
	DWORD status = 0, len = sizeof status; char size[32] = "0"; DWORD sl = sizeof size;
	HttpQueryInfoA(h, HTTP_QUERY_STATUS_CODE | HTTP_QUERY_FLAG_NUMBER, &status, &len, 0);
	HttpQueryInfoA(h, HTTP_QUERY_CONTENT_LENGTH, size, &sl, 0);
	double total = atof(size), got = 0;
	FILE* out = status == 200 ? fopen(to, "wb") : 0;
	static char buf[1 << 16]; DWORD n; int ok = out != 0, shown = -1;
	while (ok && InternetReadFile(h, buf, sizeof buf, &n) && n)
	{
		ok = fwrite(buf, 1, n, out) == n;
		got += n;
		const int pct = total > 0 ? (int)(got * 100 / total) : 0;
		if (label && pct != shown) { printf("\r  %-52.52s %3d%%", label, shown = pct); fflush(stdout); }
	}
	if (label) printf("\n");
	if (out) fclose(out);
	InternetCloseHandle(h);
	return ok && (total <= 0 || got == total);
}

static char* ReadAll(const char* path)
{
	FILE* f = fopen(path, "rb");
	if (!f) return 0;
	fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
	char* s = (char*)calloc(n + 1, 1);
	fread(s, 1, n, f); fclose(f);
	return s;
}

// Returns 1 if the install now matches the published manifest (or there was nothing to do).
static int Update(void)
{
	char url[1024];
	sprintf(url, "%s/manifest.txt%s", Base, _strnicmp(Base, "file://", 7) ? "?t=" : "");
	if (_strnicmp(Base, "file://", 7)) sprintf(url + strlen(url), "%lu", GetTickCount());
	if (!Download(url, ".manifest.new", 0)) { printf("No connection: starting the installed version.\n"); return 0; }
	char* fresh = ReadAll(".manifest.new"); char* have = ReadAll("manifest.txt");
	if (!fresh) return 0;
	if (have && !strcmp(fresh, have)) return 1;
	char version[64] = "?"; sscanf(fresh, "version %63s", version);
	printf("Updating Wildworks to %s...\n", version);
	for (char* line = strtok(fresh, "\r\n"); line; line = strtok(0, "\r\n"))
	{
		char sum[65], mode[8], path[600], now[65], part[620];
		if (sscanf(line, "%64s %7s %599[^\r\n]", sum, mode, path) != 3) continue; // the version line has two fields
		if (!SafePath(path) || strlen(sum) != 64) { printf("Bad entry in the update list; update skipped.\n"); return 0; }
		for (char* s = path; *s; ++s) if (*s == '/') *s = '\\';
		if (Sha256(path, now) && !strcmp(now, sum)) continue;
		MakeDirsFor(path);
		sprintf(part, "%s.part", path); sprintf(url, "%s/objects/%s", Base, sum);
		if (!Download(url, part, path) || !Sha256(part, now) || strcmp(now, sum))
		{
			DeleteFileA(part);
			printf("Download failed or was damaged: starting the installed version.\n");
			return 0;
		}
		MoveFileExA(part, path, MOVEFILE_REPLACE_EXISTING);
	}
	MoveFileExA(".manifest.new", "manifest.txt", MOVEFILE_REPLACE_EXISTING);
	printf("Wildworks is up to date (%s).\n", version);
	return 1;
}

static void Shortcut(int folder, const char* exe, const char* dir)
{
	char where[MAX_PATH]; WCHAR wide[MAX_PATH]; IShellLinkA* link; IPersistFile* file;
	if (FAILED(SHGetFolderPathA(0, folder, 0, 0, where))) return;
	strcat(where, "\\Wildworks.lnk");
	if (FAILED(CoCreateInstance(&CLSID_ShellLink, 0, CLSCTX_INPROC_SERVER, &IID_IShellLinkA, (void**)&link))) return;
	IShellLinkA_SetPath(link, exe); IShellLinkA_SetWorkingDirectory(link, dir); IShellLinkA_SetDescription(link, "Wildworks");
	if (SUCCEEDED(IShellLinkA_QueryInterface(link, &IID_IPersistFile, (void**)&file)))
	{
		MultiByteToWideChar(CP_ACP, 0, where, -1, wide, MAX_PATH);
		IPersistFile_Save(file, wide, TRUE); IPersistFile_Release(file);
	}
	IShellLinkA_Release(link);
}

// Setup mode: copy this program into the per-user install folder (no admin rights needed) and point shortcuts at it.
static void Install(const char* self, char dir[MAX_PATH])
{
	char exe[MAX_PATH];
	SHGetFolderPathA(0, CSIDL_LOCAL_APPDATA, 0, 0, dir);
	strcat(dir, "\\Programs"); CreateDirectoryA(dir, 0);   // not ...\Local\Wildworks: the game keeps its saves there
	strcat(dir, "\\Wildworks"); CreateDirectoryA(dir, 0);
	sprintf(exe, "%s\\WildworksLauncher.exe", dir);
	printf("Installing Wildworks to %s\n", dir);
	CopyFileA(self, exe, FALSE);
	CoInitialize(0);
	Shortcut(CSIDL_DESKTOPDIRECTORY, exe, dir); Shortcut(CSIDL_PROGRAMS, exe, dir);
	CoUninitialize();
}

int main(int argc, char** argv)
{
	if (argc > 1 && !strcmp(argv[1], "--selftest"))
	{
		char h[65]; FILE* f = fopen("selftest.tmp", "wb"); fputs("abc", f); fclose(f);
		Sha256("selftest.tmp", h); DeleteFileA("selftest.tmp");
		const int ok = !strcmp(h, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
			&& SafePath("Engine/a.dll") && !SafePath("../x") && !SafePath("C:\\x") && !SafePath("/x") && !SafePath("");
		printf(ok ? "selftest ok\n" : "selftest FAILED\n");
		return !ok;
	}
	char self[MAX_PATH], dir[MAX_PATH]; GetModuleFileNameA(0, self, MAX_PATH);
	strcpy(dir, self); *strrchr(dir, '\\') = 0;
	if (strstr(strrchr(self, '\\'), "Setup")) Install(self, dir);
	SetCurrentDirectoryA(dir);
	if (getenv("WW_UPDATE_URL")) Base = getenv("WW_UPDATE_URL");
	Net = InternetOpenA("WildworksLauncher", INTERNET_OPEN_TYPE_PRECONFIG, 0, 0, 0);
	Update();
	if (getenv("WW_NO_RUN")) return 0;
	STARTUPINFOA si = { sizeof si }; PROCESS_INFORMATION pi;
	char cmd[] = "Wildworks.exe";
	if (!CreateProcessA(0, cmd, 0, 0, FALSE, 0, 0, 0, &si, &pi))
	{
		printf("Could not start the game (Wildworks.exe is missing). Check your connection and run this again.\n");
		Sleep(8000);
		return 1;
	}
	return 0;
}
