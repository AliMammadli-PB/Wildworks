// Wildworks setup and launcher for Windows. One program, three jobs:
//   Wildworks-Setup.exe      asks once, installs itself to %LOCALAPPDATA%\Programs\Wildworks (no admin rights), then updates
//   WildworksLauncher.exe    repairs missing files, asks before downloading a new version, then starts the game
//   ... --uninstall          removes the game, its shortcuts and its "Installed apps" entry (saves are kept)
// Update protocol, shared with Wildworks.sh: <base>/manifest.txt is "version X" then "sha256 mode path" per file;
// each file is at <base>/objects/<sha256>.
// Every start checks the files themselves, never only "the manifest I saved last time": a saved manifest with no
// files behind it is how 0.2.1 setups ended up with "Wildworks.exe is missing" forever.
// Build: Tools\launcher\build.bat      Check: WildworksLauncher.exe --selftest (exit code 0)
// ponytail: the launcher does not update itself; when its protocol changes, re-upload Wildworks-Setup.exe.
#define UNICODE
#define _UNICODE
#define COBJMACROS
#define _CRT_SECURE_NO_WARNINGS
#include <windows.h>
#include <windowsx.h>
#include <shlobj.h>
#include <shellapi.h>
#include <shlwapi.h>
#include <wininet.h>
#include <bcrypt.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

#define APP L"Wildworks"
#define UNINSTALL_KEY L"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Wildworks"
#define WM_DONE (WM_APP + 1)
#define MAX_FILES 4096

// ---------------------------------------------------------------- text (en, az, tr always together)
enum { T_TAG, T_WHERE, T_NEEDS, T_DESKTOP, T_INSTALL, T_CANCEL, T_RETRY, T_CLOSE, T_PLAY, T_CONNECT, T_CHECK, T_GET, T_START,
	T_READY, T_NEW, T_NEW_SIZE, T_UPDATE, T_LATER, T_E_NET, T_E_LIST, T_E_DISK, T_E_DAMAGED, T_E_START, T_E_BUSY, T_UN_ASK, T_UN_DONE, T_UN_LEFT, T_COUNT };
static const WCHAR* Text[T_COUNT][3] = {
	{ L"Co-op factory game · test build", L"Birgə oynanan fabrik oyunu · test versiyası", L"Birlikte oynanan fabrika oyunu · test sürümü" },
	{ L"Wildworks will be installed here:", L"Wildworks bura quraşdırılacaq:", L"Wildworks buraya kurulacak:" },
	{ L"Needs about 1 GB of disk space and an internet connection.", L"Təxminən 1 GB boş yer və internet bağlantısı lazımdır.", L"Yaklaşık 1 GB boş alan ve internet bağlantısı gerekir." },
	{ L"Create a desktop shortcut", L"Masaüstündə qısayol yarat", L"Masaüstü kısayolu oluştur" },
	{ L"INSTALL", L"QURAŞDIR", L"KUR" },
	{ L"Cancel", L"Ləğv et", L"İptal" },
	{ L"TRY AGAIN", L"YENİDƏN CƏHD ET", L"TEKRAR DENE" },
	{ L"Close", L"Bağla", L"Kapat" },
	{ L"PLAY", L"OYNA", L"OYNA" },
	{ L"Connecting to playmint.tr", L"playmint.tr ilə bağlantı qurulur", L"playmint.tr bağlantısı kuruluyor" },
	{ L"Checking files", L"Fayllar yoxlanılır", L"Dosyalar denetleniyor" },
	{ L"Downloading Wildworks %hs", L"Wildworks %hs yüklənir", L"Wildworks %hs indiriliyor" },
	{ L"Starting the game", L"Oyun açılır", L"Oyun açılıyor" },
	{ L"Wildworks %hs is installed.", L"Wildworks %hs quraşdırıldı.", L"Wildworks %hs kuruldu." },
	{ L"A new version of Wildworks is out", L"Wildworks-un yeni versiyası çıxıb", L"Wildworks'ün yeni sürümü çıktı" },
	{ L"%hs  →  %hs      download: %s", L"%hs  →  %hs      yüklənəcək: %s", L"%hs  →  %hs      indirilecek: %s" },
	{ L"UPDATE", L"YENİLƏ", L"GÜNCELLE" },
	{ L"Later", L"Sonra", L"Sonra" },
	{ L"No connection to playmint.tr. Check your internet and try again.", L"playmint.tr ilə bağlantı yoxdur. İnterneti yoxla və yenidən cəhd et.", L"playmint.tr bağlantısı yok. İnterneti denetle ve tekrar dene." },
	{ L"The update list on the server is not valid. Try again in a few minutes.", L"Serverdəki yeniləmə siyahısı yararsızdır. Bir neçə dəqiqədən sonra yenidən cəhd et.", L"Sunucudaki güncelleme listesi geçersiz. Birkaç dakika sonra tekrar dene." },
	{ L"Cannot write this file. Check free disk space:", L"Bu fayl yazıla bilmir. Diskdə boş yeri yoxla:", L"Bu dosya yazılamıyor. Boş disk alanını denetle:" },
	{ L"A downloaded file arrived damaged three times:", L"Yüklənən fayl üç dəfə zədəli gəldi:", L"İndirilen dosya üç kez bozuk geldi:" },
	{ L"Wildworks.exe did not start. Windows error", L"Wildworks.exe açılmadı. Windows xətası", L"Wildworks.exe açılmadı. Windows hatası" },
	{ L"Close the running game first, then try again:", L"Əvvəl açıq oyunu bağla, sonra yenidən cəhd et:", L"Önce açık oyunu kapat, sonra tekrar dene:" },
	{ L"Remove Wildworks from this computer?\nYour saves are kept.", L"Wildworks bu kompüterdən silinsin?\nYaddaş faylların qalır.", L"Wildworks bu bilgisayardan kaldırılsın mı?\nKayıtların kalır." },
	{ L"Wildworks was removed.", L"Wildworks silindi.", L"Wildworks kaldırıldı." },
	{ L"Some files are in use and were left in:", L"Bəzi fayllar istifadədədir və burada qaldı:", L"Bazı dosyalar kullanımda ve burada kaldı:" },
};
static int Lang;
static const WCHAR* T(int id) { return Text[id][Lang]; }

// ---------------------------------------------------------------- state
typedef struct { char sum[65]; WCHAR path[400]; INT64 size; int need; } Entry;    // one manifest line
typedef struct { char sum[65]; WCHAR path[400]; INT64 size, mtime; } Known;       // a file this launcher verified before
static Entry Files[MAX_FILES]; static int NFiles;
static Known Seen[MAX_FILES]; static int NSeen;
static char Version[64] = "", OldVersion[64] = "", ManifestText[1 << 20];
static int Agreed;   // the player pressed Update on the "new version" page
static const char* Base = "https://playmint.tr/game/builds/windows";
static WCHAR Dir[MAX_PATH], Self[MAX_PATH];
static HINTERNET Net;
static FILE* Log;

enum { PAGE_WELCOME, PAGE_WORK, PAGE_ERROR, PAGE_DONE, PAGE_ASK };
static HWND Wnd; static int Page, SetupMode, WantDesktop = 1, Hover = -1, Dpi = 96;
static volatile LONG Cancel;
static CRITICAL_SECTION Lock;                     // guards Status, Detail, ErrorText
static WCHAR Status[256], Detail[512], ErrorText[768];
static volatile LONGLONG DoneBytes, TotalBytes;   // progress of the current update
static double Speed;

static void Say(const WCHAR* status, const WCHAR* detail)
{
	EnterCriticalSection(&Lock);
	if (status) wcsncpy(Status, status, 255);
	wcsncpy(Detail, detail ? detail : L"", 511);
	LeaveCriticalSection(&Lock);
}
static void Note(const char* f, ...)
{
	if (!Log) return;
	SYSTEMTIME t; GetLocalTime(&t); va_list a; va_start(a, f);
	fprintf(Log, "%02d:%02d:%02d ", t.wHour, t.wMinute, t.wSecond); vfprintf(Log, f, a); fputc('\n', Log); fflush(Log); va_end(a);
}
static int Fail(int text, const WCHAR* about, DWORD code)
{
	EnterCriticalSection(&Lock);
	if (code) _snwprintf(ErrorText, 767, L"%s %lu%s%s", T(text), code, about ? L"\n" : L"", about ? about : L"");
	else _snwprintf(ErrorText, 767, L"%s%s%s", T(text), about ? L"\n" : L"", about ? about : L"");
	LeaveCriticalSection(&Lock);
	Note("failed: %ls", ErrorText);
	return 0;
}

// ---------------------------------------------------------------- files
static void Full(const WCHAR* rel, WCHAR out[600]) { _snwprintf(out, 599, L"%s\\%s", Dir, rel); out[599] = 0; }

static int Stat(const WCHAR* path, INT64* size, INT64* mtime)
{
	WIN32_FILE_ATTRIBUTE_DATA d;
	if (!GetFileAttributesExW(path, GetFileExInfoStandard, &d) || (d.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)) return 0;
	*size = ((INT64)d.nFileSizeHigh << 32) | d.nFileSizeLow;
	*mtime = ((INT64)d.ftLastWriteTime.dwHighDateTime << 32) | d.ftLastWriteTime.dwLowDateTime;
	return 1;
}

static int Sha256(const WCHAR* path, char out[65])
{
	out[0] = 0;
	HANDLE f = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, 0, OPEN_EXISTING, FILE_FLAG_SEQUENTIAL_SCAN, 0);
	if (f == INVALID_HANDLE_VALUE) return 0;
	BCRYPT_ALG_HANDLE alg; BCRYPT_HASH_HANDLE hash; unsigned char digest[32]; DWORD n;
	char* buf = (char*)malloc(1 << 20);
	BCryptOpenAlgorithmProvider(&alg, BCRYPT_SHA256_ALGORITHM, 0, 0);
	BCryptCreateHash(alg, &hash, 0, 0, 0, 0, 0);
	while (ReadFile(f, buf, 1 << 20, &n, 0) && n && !Cancel) BCryptHashData(hash, (PUCHAR)buf, n, 0);
	BCryptFinishHash(hash, digest, 32, 0);
	BCryptDestroyHash(hash); BCryptCloseAlgorithmProvider(alg, 0); CloseHandle(f); free(buf);
	for (int i = 0; i < 32; ++i) sprintf(out + i * 2, "%02x", digest[i]);
	return 1;
}

// Only paths that stay inside the install folder.
static int SafePath(const char* p)
{
	return p[0] && p[0] != '/' && p[0] != '\\' && !strstr(p, "..") && !strchr(p, ':');
}

static void MakeDirsFor(WCHAR* path)
{
	for (WCHAR* s = path + 3; *s; ++s)
		if (*s == L'\\') { *s = 0; CreateDirectoryW(path, 0); *s = L'\\'; }
}

// Fills Files from manifest text. Returns the number of files, or -1 unless the text is a whole, sane manifest
// that includes the game's own program: an empty or half-written list must never count as "nothing to do".
static int Parse(char* text)
{
	NFiles = 0; Version[0] = 0; int game = 0;
	for (char* line = strtok(text, "\r\n"); line; line = strtok(0, "\r\n"))
	{
		char sum[65], mode[8], path[400];
		if (!Version[0]) { if (sscanf(line, "version %63s", Version) != 1) return -1; continue; }
		if (sscanf(line, "%64s %7s %399[^\r\n]", sum, mode, path) != 3 || strlen(sum) != 64 || strspn(sum, "0123456789abcdef") != 64) return -1;
		if (!SafePath(path) || NFiles == MAX_FILES) return -1;
		game |= !strcmp(path, "Wildworks.exe");
		for (char* s = path; *s; ++s) if (*s == '/') *s = '\\';
		Entry* e = &Files[NFiles++]; memset(e, 0, sizeof *e);
		strcpy(e->sum, sum); MultiByteToWideChar(CP_UTF8, 0, path, -1, e->path, 400);
	}
	return Version[0] && game ? NFiles : -1;
}

// installed.txt: what was verified, so a normal start compares sizes and dates instead of hashing 900 MB.
static void LoadSeen(void)
{
	WCHAR p[600]; Full(L"installed.txt", p); FILE* f = _wfopen(p, L"rb"); NSeen = 0;
	if (!f) return;
	char line[1200], path[800];
	while (NSeen < MAX_FILES && fgets(line, sizeof line, f))
	{
		Known* k = &Seen[NSeen];
		if (sscanf(line, "%64s %lld %lld %799[^\r\n]", k->sum, &k->size, &k->mtime, path) != 4) continue;
		MultiByteToWideChar(CP_UTF8, 0, path, -1, k->path, 400); ++NSeen;
	}
	fclose(f);
}
static void SaveSeen(void)
{
	WCHAR p[600]; Full(L"installed.txt", p); FILE* f = _wfopen(p, L"wb");
	if (!f) return;
	for (int i = 0; i < NSeen; ++i)
	{
		char path[800]; WideCharToMultiByte(CP_UTF8, 0, Seen[i].path, -1, path, 800, 0, 0);
		fprintf(f, "%s %lld %lld %s\n", Seen[i].sum, Seen[i].size, Seen[i].mtime, path);
	}
	fclose(f);
}
static Known* FindSeen(const WCHAR* path)
{
	for (int i = 0; i < NSeen; ++i) if (!_wcsicmp(Seen[i].path, path)) return &Seen[i];
	return 0;
}
static void Remember(const Entry* e)
{
	WCHAR p[600]; Full(e->path, p);
	Known* k = FindSeen(e->path);
	if (!k) { if (NSeen == MAX_FILES) return; k = &Seen[NSeen++]; wcscpy(k->path, e->path); }
	strcpy(k->sum, e->sum); Stat(p, &k->size, &k->mtime);
}
// Is this file on disk exactly what the manifest names?
static int Have(const Entry* e)
{
	WCHAR p[600]; INT64 size, mtime; char now[65]; Full(e->path, p);
	if (!Stat(p, &size, &mtime)) return 0;
	const Known* k = FindSeen(e->path);
	if (k && k->size == size && k->mtime == mtime && !strcmp(k->sum, e->sum)) return 1;
	return Sha256(p, now) && !strcmp(now, e->sum);
}

// ---------------------------------------------------------------- network
// Opens a GET that starts at byte `from`. length is what the server will still send (-1 unknown).
static HINTERNET Get(const char* url, INT64 from, DWORD* status, INT64* length)
{
	char range[64] = ""; if (from > 0) sprintf(range, "Range: bytes=%lld-\r\n", from);
	const DWORD flags = INTERNET_FLAG_RELOAD | INTERNET_FLAG_NO_CACHE_WRITE | INTERNET_FLAG_KEEP_CONNECTION | (strncmp(url, "https", 5) ? 0 : INTERNET_FLAG_SECURE);
	HINTERNET h = InternetOpenUrlA(Net, url, range[0] ? range : 0, range[0] ? (DWORD)-1 : 0, flags, 0);
	if (!h) return 0;
	DWORD len = sizeof *status; char size[32] = ""; DWORD sl = sizeof size;
	*status = 0; HttpQueryInfoA(h, HTTP_QUERY_STATUS_CODE | HTTP_QUERY_FLAG_NUMBER, status, &len, 0);
	*length = HttpQueryInfoA(h, HTTP_QUERY_CONTENT_LENGTH, size, &sl, 0) ? _atoi64(size) : -1;
	return h;
}

static int FetchManifest(void)
{
	char url[600]; DWORD status, n; INT64 length; int got = 0;
	sprintf(url, "%s/manifest.txt?t=%lu", Base, GetTickCount()); ManifestText[0] = 0;
	HINTERNET h = Get(url, 0, &status, &length);
	if (!h) return 0;
	while (status == 200 && got < (int)sizeof ManifestText - 1 && InternetReadFile(h, ManifestText + got, sizeof ManifestText - 1 - got, &n) && n) got += n;
	InternetCloseHandle(h); ManifestText[got] = 0;
	return status == 200 && got > 0 && (length < 0 || length == got);
}

// Downloads one file into <path>.part (continuing a part left by an earlier try), checks it, then moves it into place.
static int Fetch(Entry* e)
{
	WCHAR path[600], part[620]; char url[600], now[65]; int damaged = 0;
	Full(e->path, path); _snwprintf(part, 619, L"%s.part", path); MakeDirsFor(path);
	sprintf(url, "%s/objects/%s", Base, e->sum);
	const LONGLONG before = DoneBytes;
	for (int tries = 0; tries < 6 && !Cancel; ++tries)
	{
		INT64 have = 0, mtime, length; DWORD status, n, wrote;
		Stat(part, &have, &mtime);
		if (e->size > 0 && have > e->size) { DeleteFileW(part); have = 0; }
		InterlockedExchange64(&DoneBytes, before + have);
		if (!(e->size > 0 && have == e->size))
		{
			HINTERNET h = Get(url, have, &status, &length);
			if (!h) { Note("no connection for %ls (%lu)", e->path, GetLastError()); Sleep(1500); continue; }
			if (status == 416 || (have > 0 && status == 200)) { InternetCloseHandle(h); DeleteFileW(part); continue; }   // server will not continue the part
			if (status != 200 && status != 206) { InternetCloseHandle(h); Note("http %lu for %ls", status, e->path); Sleep(1500); continue; }
			HANDLE out = CreateFileW(part, FILE_APPEND_DATA, FILE_SHARE_READ, 0, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
			if (out == INVALID_HANDLE_VALUE) { InternetCloseHandle(h); return Fail(T_E_DISK, path, 0); }
			char* buf = (char*)malloc(1 << 18); int ok = 1; INT64 got = 0;
			while (!Cancel && InternetReadFile(h, buf, 1 << 18, &n) && n)
			{
				if (!WriteFile(out, buf, n, &wrote, 0) || wrote != n) { ok = 0; break; }
				got += n; InterlockedExchangeAdd64(&DoneBytes, n);
			}
			free(buf); CloseHandle(out); InternetCloseHandle(h);
			if (!ok) return Fail(T_E_DISK, path, 0);
			if (Cancel) return 0;
			if (length >= 0 && got != length) { Note("connection dropped in %ls at %lld of %lld", e->path, got, length); Sleep(1000); continue; }
		}
		if (Sha256(part, now) && !strcmp(now, e->sum))
		{
			if (!MoveFileExW(part, path, MOVEFILE_REPLACE_EXISTING)) return Fail(T_E_BUSY, path, 0);
			Remember(e); SaveSeen();
			return 1;
		}
		if (Cancel) return 0;
		Note("damaged download of %ls (%s)", e->path, now); DeleteFileW(part);
		if (++damaged == 3) return Fail(T_E_DAMAGED, e->path, 0);
	}
	return Cancel ? 0 : Fail(T_E_NET, 0, 0);
}

static int Installed(void)
{
	WCHAR p[600]; INT64 a, b; Full(L"Wildworks.exe", p);
	return Stat(p, &a, &b) && FindSeen(L"Wildworks.exe");
}

static void Register(void);
// Returns 1 when the install matches the published version, or when the server cannot be reached but a game is installed;
// 2 when a newer version is out and the player has not agreed to download it yet (the launcher never updates unasked).
static int Update(void)
{
	WCHAR text[300];
	LoadSeen();
	{ WCHAR p[600]; Full(L"manifest.txt", p); FILE* f = _wfopen(p, L"rb"); OldVersion[0] = 0; if (f) { if (fscanf(f, "version %63s", OldVersion) != 1) OldVersion[0] = 0; fclose(f); } }
	Say(T(T_CONNECT), 0);
	int listed = -1;
	for (int tries = 0; tries < 3 && !Cancel; ++tries)
	{
		if (FetchManifest()) { static char copy[sizeof ManifestText]; strcpy(copy, ManifestText); listed = Parse(copy); if (listed > 0) break; Note("bad manifest"); }
		else Note("manifest: no connection (%lu)", GetLastError());
		Sleep(1200);
	}
	if (Cancel) return 0;
	if (listed <= 0)
	{
		if (Installed()) { Note("offline: starting the installed version"); return 1; }
		return Fail(ManifestText[0] ? T_E_LIST : T_E_NET, 0, 0);
	}
	Say(T(T_CHECK), 0);
	int need = 0;
	for (int i = 0; i < NFiles && !Cancel; ++i) if ((Files[i].need = !Have(&Files[i])) != 0) ++need; else Remember(&Files[i]);
	if (Cancel) return 0;
	Note("version %s: %d files, %d to download", Version, NFiles, need);
	if (need)
	{
		LONGLONG total = 0;
		for (int i = 0; i < NFiles && !Cancel; ++i) if (Files[i].need)   // ask for each size first, so the bar shows real bytes
		{
			char url[600]; DWORD status; sprintf(url, "%s/objects/%s", Base, Files[i].sum);
			HINTERNET h = Get(url, 0, &status, &Files[i].size);
			if (h) InternetCloseHandle(h);
			if (!h || status != 200 || Files[i].size < 0) { Files[i].size = 0; total = -1; break; }
			total += Files[i].size;
		}
		InterlockedExchange64(&DoneBytes, 0); InterlockedExchange64(&TotalBytes, total > 0 ? total : 0);
		if (Cancel) return 0;
		// Missing or damaged files of the same version are simply repaired; a different version is the player's call.
		if (!SetupMode && !Agreed && OldVersion[0] && strcmp(OldVersion, Version) && Installed()) { Note("new version %s over %s: asking", Version, OldVersion); return 2; }
		_snwprintf(text, 299, T(T_GET), Version); Say(text, 0);
		int done = 0;
		for (int i = 0; i < NFiles; ++i) if (Files[i].need)
		{
			if (Cancel) return 0;
			const WCHAR* name = wcsrchr(Files[i].path, L'\\'); Say(0, name ? name + 1 : Files[i].path);
			if (!Fetch(&Files[i])) return 0;
			if (total <= 0) { InterlockedExchange64(&TotalBytes, need); InterlockedExchange64(&DoneBytes, ++done); }
		}
	}
	for (int i = 0; i < NSeen; )   // drop files an older version installed and this one no longer has
	{
		int listedNow = 0;
		for (int j = 0; j < NFiles && !listedNow; ++j) listedNow = !_wcsicmp(Files[j].path, Seen[i].path);
		if (listedNow) { ++i; continue; }
		WCHAR p[600]; Full(Seen[i].path, p); DeleteFileW(p); Note("removed %ls", Seen[i].path);
		Seen[i] = Seen[--NSeen];
	}
	SaveSeen();
	WCHAR p[600]; Full(L"manifest.txt", p); FILE* f = _wfopen(p, L"wb");
	if (f) { fputs(ManifestText, f); fclose(f); }
	Full(L".manifest.new", p); DeleteFileW(p);   // left by the 0.2.1 launcher
	Register();
	return 1;
}

static int StartGame(void)
{
	WCHAR exe[600]; STARTUPINFOW si = { sizeof si }; PROCESS_INFORMATION pi; Full(L"Wildworks.exe", exe);
	if (_wgetenv(L"WW_NO_RUN")) return 1;
	if (!CreateProcessW(exe, 0, 0, 0, FALSE, 0, 0, Dir, &si, &pi)) return Fail(T_E_START, exe, GetLastError());
	CloseHandle(pi.hThread); CloseHandle(pi.hProcess);
	return 1;
}

static DWORD WINAPI Work(void* unused)
{
	(void)unused;
	int ok = Update();
	if (ok == 1 && !SetupMode) { Say(T(T_START), 0); ok = StartGame(); }
	PostMessageW(Wnd, WM_DONE, ok, 0);
	return 0;
}

// ---------------------------------------------------------------- install / uninstall
static void Shortcut(int folder, const WCHAR* exe, int make)
{
	WCHAR where[MAX_PATH]; IShellLinkW* link; IPersistFile* file;
	if (FAILED(SHGetFolderPathW(0, folder, 0, 0, where))) return;
	wcscat(where, L"\\Wildworks.lnk");
	if (!make) { DeleteFileW(where); return; }
	if (FAILED(CoCreateInstance(&CLSID_ShellLink, 0, CLSCTX_INPROC_SERVER, &IID_IShellLinkW, (void**)&link))) return;
	IShellLinkW_SetPath(link, exe); IShellLinkW_SetWorkingDirectory(link, Dir); IShellLinkW_SetIconLocation(link, exe, 0);
	IShellLinkW_SetDescription(link, APP);
	if (SUCCEEDED(IShellLinkW_QueryInterface(link, &IID_IPersistFile, (void**)&file))) { IPersistFile_Save(file, where, TRUE); IPersistFile_Release(file); }
	IShellLinkW_Release(link);
}

// The "Installed apps" entry. Written at install and again after each update, so the version shown there is true.
static void Register(void)
{
	HKEY k; WCHAR exe[600], s[700]; DWORD one = 1, kb = 0;
	if (!SetupMode) { if (RegOpenKeyExW(HKEY_CURRENT_USER, UNINSTALL_KEY, 0, KEY_SET_VALUE, &k)) return; RegCloseKey(k); }   // a copied folder is not an install
	if (RegCreateKeyExW(HKEY_CURRENT_USER, UNINSTALL_KEY, 0, 0, 0, KEY_SET_VALUE, 0, &k, 0)) return;
	Full(L"WildworksLauncher.exe", exe);
	for (int i = 0; i < NSeen; ++i) kb += (DWORD)(Seen[i].size / 1024);
	#define STR(name, value) RegSetValueExW(k, name, 0, REG_SZ, (const BYTE*)(value), (DWORD)(wcslen(value) + 1) * sizeof(WCHAR))
	STR(L"DisplayName", APP); STR(L"DisplayIcon", exe); STR(L"Publisher", L"Playmint"); STR(L"InstallLocation", Dir);
	STR(L"URLInfoAbout", L"https://playmint.tr/game/");
	_snwprintf(s, 699, L"\"%s\" --uninstall", exe); STR(L"UninstallString", s);
	if (Version[0]) { _snwprintf(s, 699, L"%hs", Version); STR(L"DisplayVersion", s); }
	RegSetValueExW(k, L"NoModify", 0, REG_DWORD, (const BYTE*)&one, 4); RegSetValueExW(k, L"NoRepair", 0, REG_DWORD, (const BYTE*)&one, 4);
	if (kb) RegSetValueExW(k, L"EstimatedSize", 0, REG_DWORD, (const BYTE*)&kb, 4);
	RegCloseKey(k);
}

static int Install(void)
{
	WCHAR exe[600], parent[MAX_PATH];
	wcscpy(parent, Dir); *wcsrchr(parent, L'\\') = 0; CreateDirectoryW(parent, 0); CreateDirectoryW(Dir, 0);
	Full(L"WildworksLauncher.exe", exe);
	if (!Log) { WCHAR p[600]; Full(L"launcher.log", p); Log = _wfopen(p, L"wb"); }
	if (_wcsicmp(Self, exe) && !CopyFileW(Self, exe, FALSE) && GetLastError() != ERROR_SHARING_VIOLATION) return Fail(T_E_DISK, exe, 0);
	Shortcut(CSIDL_PROGRAMS, exe, 1); Shortcut(CSIDL_DESKTOPDIRECTORY, exe, WantDesktop);
	Register();
	return 1;
}

// Windows cannot delete a running program, so "--uninstall" hands over to a copy of itself in %TEMP%.
static int Uninstall(const WCHAR* dir)
{
	WCHAR temp[MAX_PATH], cmd[900], probe[MAX_PATH + 40]; STARTUPINFOW si = { sizeof si }; PROCESS_INFORMATION pi;
	if (!dir)
	{
		if (MessageBoxW(0, T(T_UN_ASK), APP, MB_YESNO | MB_ICONQUESTION | MB_DEFBUTTON2) != IDYES) return 0;
		GetTempPathW(MAX_PATH - 30, temp); wcscat(temp, L"WildworksUninstall.exe");
		if (!CopyFileW(Self, temp, FALSE)) return 1;
		_snwprintf(cmd, 899, L"\"%s\" --uninstall-from \"%s\"", temp, Dir);
		if (CreateProcessW(temp, cmd, 0, 0, FALSE, 0, 0, 0, &si, &pi)) { CloseHandle(pi.hThread); CloseHandle(pi.hProcess); }
		return 0;
	}
	// Refuse anything that is not a Wildworks install folder: this deletes a whole tree.
	_snwprintf(probe, MAX_PATH + 39, L"%s\\WildworksLauncher.exe", dir);
	const WCHAR* leaf = wcsrchr(dir, L'\\');
	if (!leaf || _wcsicmp(leaf, L"\\Wildworks") || GetFileAttributesW(probe) == INVALID_FILE_ATTRIBUTES) return 1;
	wcscpy(Dir, dir);
	Shortcut(CSIDL_PROGRAMS, 0, 0); Shortcut(CSIDL_DESKTOPDIRECTORY, 0, 0);
	RegDeleteKeyW(HKEY_CURRENT_USER, UNINSTALL_KEY);
	WCHAR from[MAX_PATH + 2] = { 0 }; wcscpy(from, dir);   // double-null terminated list
	SHFILEOPSTRUCTW op = { 0, FO_DELETE, from, 0, FOF_NO_UI };
	for (int i = 0; i < 20; ++i) { Sleep(250); if (!SHFileOperationW(&op) || GetFileAttributesW(dir) == INVALID_FILE_ATTRIBUTES) break; }
	if (GetFileAttributesW(dir) == INVALID_FILE_ATTRIBUTES) MessageBoxW(0, T(T_UN_DONE), APP, MB_OK | MB_ICONINFORMATION);
	else { _snwprintf(cmd, 899, L"%s\n%s", T(T_UN_LEFT), dir); MessageBoxW(0, cmd, APP, MB_OK | MB_ICONWARNING); }
	return 0;
}

// ---------------------------------------------------------------- window (brand: docs/brand-guidelines.md)
#define INK RGB(0x0B, 0x11, 0x14)
#define SLATE RGB(0x18, 0x24, 0x2A)
#define LINE RGB(0x2B, 0x3D, 0x44)
#define BONE RGB(0xE6, 0xEC, 0xE8)
#define MIST RGB(0x8F, 0xA3, 0xA6)
#define EMBER RGB(0xF2, 0x8A, 0x3C)
#define RUST RGB(0xE5, 0x53, 0x3A)
#define ON_EMBER RGB(0x0B, 0x07, 0x03)
#define W 560
#define H 316
static int S(int v) { return MulDiv(v, Dpi, 96); }
enum { B_MAIN, B_SIDE, B_CHECK, B_COUNT };
static RECT Hit[B_COUNT];

static HFONT Font(int px, int weight)
{
	return CreateFontW(-S(px), 0, 0, 0, weight, 0, 0, 0, DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, L"Segoe UI");
}
static void Fill(HDC dc, int x, int y, int w, int h, COLORREF c)
{
	RECT r = { S(x), S(y), S(x + w), S(y + h) }; HBRUSH b = CreateSolidBrush(c); FillRect(dc, &r, b); DeleteObject(b);
}
static void Label(HDC dc, const WCHAR* s, int x, int y, int w, int h, int px, int weight, COLORREF c, UINT how)
{
	RECT r = { S(x), S(y), S(x + w), S(y + h) }; HFONT f = Font(px, weight); HGDIOBJ old = SelectObject(dc, f);
	SetTextColor(dc, c); SetBkMode(dc, TRANSPARENT); DrawTextW(dc, s, -1, &r, how | DT_NOPREFIX);
	SelectObject(dc, old); DeleteObject(f);
}
static void Button(HDC dc, int id, const WCHAR* s, int x, int primary)
{
	const int w = 148, y = H - 64, h = 40;
	SetRect(&Hit[id], S(x), S(y), S(x + w), S(y + h));
	if (primary) Fill(dc, x, y, w, h, Hover == id ? RGB(0xFF, 0xA2, 0x5C) : EMBER);
	else { Fill(dc, x, y, w, h, LINE); Fill(dc, x + 2, y + 2, w - 4, h - 4, Hover == id ? SLATE : INK); }
	Label(dc, s, x, y, w, h, 14, primary ? 700 : 400, primary ? ON_EMBER : BONE, DT_CENTER | DT_VCENTER | DT_SINGLELINE);
}
static void Size(LONGLONG bytes, WCHAR out[32])
{
	if (bytes >= 1 << 30) _snwprintf(out, 31, L"%.2f GB", bytes / 1073741824.0); else _snwprintf(out, 31, L"%.0f MB", bytes / 1048576.0);
}

static void Paint(HDC dc)
{
	WCHAR status[256], detail[512], error[768], s[900], a[32], b[32];
	EnterCriticalSection(&Lock); wcscpy(status, Status); wcscpy(detail, Detail); wcscpy(error, ErrorText); LeaveCriticalSection(&Lock);
	Fill(dc, 0, 0, W, H, INK);
	DrawIconEx(dc, S(32), S(28), (HICON)LoadImageW(GetModuleHandleW(0), MAKEINTRESOURCEW(1), IMAGE_ICON, S(48), S(48), LR_SHARED), S(48), S(48), 0, 0, DI_NORMAL);
	Label(dc, APP, 96, 24, 400, 34, 26, 600, BONE, DT_SINGLELINE);
	Label(dc, T(T_TAG), 97, 58, 430, 20, 13, 400, MIST, DT_SINGLELINE);
	Fill(dc, 32, 98, W - 64, 2, LINE);
	for (int i = 0; i < B_COUNT; ++i) SetRectEmpty(&Hit[i]);
	if (Page == PAGE_WELCOME)
	{
		Label(dc, T(T_WHERE), 32, 116, W - 64, 22, 15, 400, BONE, DT_SINGLELINE);
		Label(dc, Dir, 32, 140, W - 64, 20, 13, 400, MIST, DT_SINGLELINE | DT_PATH_ELLIPSIS);
		Label(dc, T(T_NEEDS), 32, 164, W - 64, 20, 13, 400, MIST, DT_SINGLELINE);
		SetRect(&Hit[B_CHECK], S(32), S(196), S(360), S(220));
		Fill(dc, 32, 198, 18, 18, Hover == B_CHECK ? BONE : MIST); Fill(dc, 34, 200, 14, 14, INK);
		if (WantDesktop) Fill(dc, 37, 203, 8, 8, EMBER);
		Label(dc, T(T_DESKTOP), 60, 196, 300, 22, 14, 400, BONE, DT_SINGLELINE | DT_VCENTER);
		Button(dc, B_SIDE, T(T_CANCEL), W - 32 - 148 - 12 - 148, 0); Button(dc, B_MAIN, T(T_INSTALL), W - 32 - 148, 1);
	}
	else if (Page == PAGE_WORK)
	{
		const LONGLONG done = DoneBytes, total = TotalBytes;
		Label(dc, status, 32, 116, W - 64, 22, 15, 400, BONE, DT_SINGLELINE | DT_END_ELLIPSIS);
		Label(dc, detail, 32, 142, W - 64, 20, 13, 400, MIST, DT_SINGLELINE | DT_END_ELLIPSIS);
		Fill(dc, 32, 176, W - 64, 8, SLATE);
		if (total > 0) Fill(dc, 32, 176, (int)((W - 64) * (double)(done > total ? total : done) / total), 8, EMBER);
		if (total > MAX_FILES)   // bytes, not a file count
		{
			Size(done, a); Size(total, b); _snwprintf(s, 899, L"%s / %s", a, b);
			Label(dc, s, 32, 192, 260, 20, 13, 400, MIST, DT_SINGLELINE);
			if (Speed > 0) { _snwprintf(s, 899, L"%.1f MB/s", Speed / 1048576.0); Label(dc, s, W - 32 - 200, 192, 200, 20, 13, 400, MIST, DT_SINGLELINE | DT_RIGHT); }
		}
		Button(dc, B_SIDE, T(T_CANCEL), W - 32 - 148, 0);
	}
	else if (Page == PAGE_ERROR)
	{
		Fill(dc, 32, 116, 4, 76, RUST);
		Label(dc, error, 48, 114, W - 80, 84, 14, 400, BONE, DT_WORDBREAK | DT_PATH_ELLIPSIS);
		Button(dc, B_SIDE, T(T_CLOSE), W - 32 - 148 - 12 - 148, 0); Button(dc, B_MAIN, T(T_RETRY), W - 32 - 148, 1);
	}
	else if (Page == PAGE_ASK)
	{
		Fill(dc, 32, 116, 4, 48, EMBER);
		Label(dc, T(T_NEW), 48, 114, W - 80, 24, 16, 600, BONE, DT_SINGLELINE);
		Size(TotalBytes, a); _snwprintf(s, 899, T(T_NEW_SIZE), OldVersion, Version, TotalBytes > 0 ? a : L"?");
		Label(dc, s, 48, 142, W - 80, 20, 13, 400, MIST, DT_SINGLELINE);
		Button(dc, B_SIDE, T(T_LATER), W - 32 - 148 - 12 - 148, 0); Button(dc, B_MAIN, T(T_UPDATE), W - 32 - 148, 1);
	}
	else
	{
		_snwprintf(s, 899, T(T_READY), Version[0] ? Version : "");
		Label(dc, s, 32, 116, W - 64, 22, 15, 400, BONE, DT_SINGLELINE);
		Label(dc, Dir, 32, 142, W - 64, 20, 13, 400, MIST, DT_SINGLELINE | DT_PATH_ELLIPSIS);
		Button(dc, B_SIDE, T(T_CLOSE), W - 32 - 148 - 12 - 148, 0); Button(dc, B_MAIN, T(T_PLAY), W - 32 - 148, 1);
	}
}

static void Begin(void)
{
	Cancel = 0; DoneBytes = TotalBytes = 0; Speed = 0; Page = PAGE_WORK; Say(T(T_CONNECT), 0);
	if (SetupMode && !Install()) { Page = PAGE_ERROR; InvalidateRect(Wnd, 0, FALSE); return; }
	CloseHandle(CreateThread(0, 0, Work, 0, 0, 0));
	InvalidateRect(Wnd, 0, FALSE);
}
static void Press(int id)
{
	if (id == B_CHECK && Page == PAGE_WELCOME) { WantDesktop = !WantDesktop; InvalidateRect(Wnd, 0, FALSE); }
	else if (id == B_SIDE && Page == PAGE_ASK) { if (StartGame()) DestroyWindow(Wnd); else { Page = PAGE_ERROR; InvalidateRect(Wnd, 0, FALSE); } }   // "Later": play what is installed
	else if (id == B_MAIN && Page == PAGE_ASK) { Agreed = 1; Begin(); }
	else if (id == B_SIDE) SendMessageW(Wnd, WM_CLOSE, 0, 0);
	else if (id == B_MAIN && (Page == PAGE_WELCOME || Page == PAGE_ERROR)) Begin();
	else if (id == B_MAIN && Page == PAGE_DONE) { if (StartGame()) DestroyWindow(Wnd); else { Page = PAGE_ERROR; InvalidateRect(Wnd, 0, FALSE); } }
}

static LRESULT CALLBACK Proc(HWND w, UINT m, WPARAM wp, LPARAM lp)
{
	static LONGLONG last; static DWORD lastTick;
	switch (m)
	{
	case WM_PAINT:
	{
		PAINTSTRUCT ps; HDC dc = BeginPaint(w, &ps); RECT r; GetClientRect(w, &r);
		HDC mem = CreateCompatibleDC(dc); HBITMAP bmp = CreateCompatibleBitmap(dc, r.right, r.bottom); HGDIOBJ old = SelectObject(mem, bmp);
		Paint(mem); BitBlt(dc, 0, 0, r.right, r.bottom, mem, 0, 0, SRCCOPY);
		SelectObject(mem, old); DeleteObject(bmp); DeleteDC(mem); EndPaint(w, &ps);
		return 0;
	}
	case WM_ERASEBKGND: return 1;
	case WM_TIMER:
		if (Page == PAGE_WORK)
		{
			const DWORD now = GetTickCount(); const LONGLONG done = DoneBytes;
			if (now - lastTick >= 500)
			{
				const double rate = done >= last && TotalBytes > MAX_FILES ? (done - last) * 1000.0 / (now - lastTick) : 0;
				Speed = Speed > 0 && rate > 0 ? Speed * .7 + rate * .3 : rate; last = done; lastTick = now;
			}
			InvalidateRect(w, 0, FALSE);
		}
		return 0;
	case WM_MOUSEMOVE:
	{
		POINT p = { GET_X_LPARAM(lp), GET_Y_LPARAM(lp) }; int over = -1;
		for (int i = 0; i < B_COUNT; ++i) if (PtInRect(&Hit[i], p)) over = i;
		if (over != Hover) { Hover = over; InvalidateRect(w, 0, FALSE); }
		return 0;
	}
	case WM_SETCURSOR:
		if (LOWORD(lp) == HTCLIENT) { SetCursor(LoadCursorW(0, Hover >= 0 ? IDC_HAND : IDC_ARROW)); return 1; }
		break;
	case WM_LBUTTONUP:
	{
		POINT p = { GET_X_LPARAM(lp), GET_Y_LPARAM(lp) };
		for (int i = 0; i < B_COUNT; ++i) if (PtInRect(&Hit[i], p)) { Press(i); break; }
		return 0;
	}
	case WM_KEYDOWN:
		if (wp == VK_RETURN && !IsRectEmpty(&Hit[B_MAIN])) Press(B_MAIN);
		else if (wp == VK_ESCAPE) Press(B_SIDE);
		else if (wp == VK_SPACE) Press(B_CHECK);
		return 0;
	case WM_DONE:
		if (Cancel) { DestroyWindow(w); return 0; }
		if (!wp) Page = PAGE_ERROR;
		else if (wp == 2) Page = PAGE_ASK;
		else if (SetupMode && !_wgetenv(L"WW_NO_RUN")) Page = PAGE_DONE;
		else { DestroyWindow(w); return 0; }
		FlashWindow(w, TRUE); InvalidateRect(w, 0, FALSE);
		return 0;
	case WM_CLOSE:
		if (Page == PAGE_WORK) { Cancel = 1; Say(T(T_CANCEL), 0); return 0; }   // the worker answers with WM_DONE; parts stay for next time
		DestroyWindow(w); return 0;
	case WM_DESTROY: PostQuitMessage(0); return 0;
	}
	return DefWindowProcW(w, m, wp, lp);
}

static int SelfTest(void)
{
	char h[65]; WCHAR tmp[MAX_PATH]; GetTempPathW(MAX_PATH - 20, tmp); wcscat(tmp, L"ww-selftest.tmp");
	FILE* f = _wfopen(tmp, L"wb"); fputs("abc", f); fclose(f); Sha256(tmp, h); DeleteFileW(tmp);
	char good[] = "version 1.2\n" "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad x Wildworks.exe\n"
		"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad - Engine/a b.dll\n";
	char empty[] = "", cut[] = "version 1.2\n", nogame[] = "version 1.2\nba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad - a.dll\n";
	char escape[] = "version 1\nba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad x Wildworks.exe\nba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad - ../x\n";
	return !(!strcmp(h, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
		&& SafePath("Engine/a.dll") && !SafePath("../x") && !SafePath("C:\\x") && !SafePath("/x") && !SafePath("")
		&& Parse(good) == 2 && !strcmp(Version, "1.2") && !wcscmp(Files[1].path, L"Engine\\a b.dll")
		&& Parse(empty) == -1 && Parse(cut) == -1 && Parse(nogame) == -1 && Parse(escape) == -1);
}

int WINAPI wWinMain(HINSTANCE inst, HINSTANCE prev, PWSTR line, int show)
{
	(void)prev; (void)line; (void)show;
	int argc; WCHAR** argv = CommandLineToArgvW(GetCommandLineW(), &argc);
	const LANGID ui = PRIMARYLANGID(GetUserDefaultUILanguage()); Lang = ui == LANG_AZERI ? 1 : ui == LANG_TURKISH ? 2 : 0;
	InitializeCriticalSection(&Lock);
	GetModuleFileNameW(0, Self, MAX_PATH);
	wcscpy(Dir, Self); *wcsrchr(Dir, L'\\') = 0;
	if (argc > 1 && !wcscmp(argv[1], L"--selftest")) return SelfTest();
	if (argc > 1 && !wcscmp(argv[1], L"--uninstall")) return Uninstall(0);
	if (argc > 2 && !wcscmp(argv[1], L"--uninstall-from")) { CoInitialize(0); return Uninstall(argv[2]); }

	const WCHAR* name = wcsrchr(Self, L'\\');
	int silent = argc > 1 && !wcscmp(argv[1], L"--install");
	SetupMode = silent || StrStrIW(name, L"Setup") != 0;
	if (SetupMode)
	{
		if (_wgetenv(L"WW_INSTALL_DIR")) wcsncpy(Dir, _wgetenv(L"WW_INSTALL_DIR"), MAX_PATH - 1);   // for testing
		else { SHGetFolderPathW(0, CSIDL_LOCAL_APPDATA, 0, 0, Dir); wcscat(Dir, L"\\Programs\\Wildworks"); }   // not ...\Local\Wildworks: the game keeps its saves there
	}
	// One launcher per install folder. Two at once used to write over each other's downloads.
	WCHAR mutex[MAX_PATH + 32]; _snwprintf(mutex, MAX_PATH + 31, L"WildworksLauncher:%s", Dir);
	for (WCHAR* s = mutex; *s; ++s) if (*s == L'\\') *s = L'/';
	CreateMutexW(0, TRUE, mutex);
	if (GetLastError() == ERROR_ALREADY_EXISTS)
	{
		HWND other = FindWindowW(L"WildworksLauncher", 0);
		if (other) { ShowWindow(other, SW_RESTORE); SetForegroundWindow(other); }
		return 0;
	}
	CoInitialize(0);
	static char base[600];
	if (_wgetenv(L"WW_UPDATE_URL")) { WideCharToMultiByte(CP_UTF8, 0, _wgetenv(L"WW_UPDATE_URL"), -1, base, 600, 0, 0); Base = base; }
	Net = InternetOpenA("WildworksLauncher", INTERNET_OPEN_TYPE_PRECONFIG, 0, 0, 0);
	if (!SetupMode) { WCHAR p[600]; Full(L"launcher.log", p); Log = _wfopen(p, L"wb"); }

	WNDCLASSW wc = { 0 }; wc.lpfnWndProc = Proc; wc.hInstance = inst; wc.lpszClassName = L"WildworksLauncher";
	wc.hIcon = LoadIconW(inst, MAKEINTRESOURCEW(1)); wc.hCursor = LoadCursorW(0, IDC_ARROW);
	RegisterClassW(&wc);
	const DWORD style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX;
	Wnd = CreateWindowExW(0, wc.lpszClassName, APP, style, CW_USEDEFAULT, CW_USEDEFAULT, W, H, 0, 0, inst, 0);
	Dpi = GetDpiForWindow(Wnd);
	RECT r = { 0, 0, S(W), S(H) }, area; AdjustWindowRectExForDpi(&r, style, FALSE, 0, Dpi);
	SystemParametersInfoW(SPI_GETWORKAREA, 0, &area, 0);
	SetWindowPos(Wnd, 0, (area.left + area.right - (r.right - r.left)) / 2, (area.top + area.bottom - (r.bottom - r.top)) / 2, r.right - r.left, r.bottom - r.top, SWP_NOZORDER);
	SetTimer(Wnd, 1, 100, 0);
	if (SetupMode && !silent) Page = PAGE_WELCOME;
	else Begin();
	ShowWindow(Wnd, SW_SHOW); SetForegroundWindow(Wnd);
	MSG msg;
	while (GetMessageW(&msg, 0, 0, 0)) { TranslateMessage(&msg); DispatchMessageW(&msg); }
	return Page == PAGE_ERROR;
}
