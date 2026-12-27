// Wildworks setup and launcher for Windows. One program, three jobs:
//   23-16-Setup.exe          asks once where to (Program Files\Wildworks unless changed; Windows asks for permission once), installs itself there, then updates
//   WildworksLauncher.exe    a window with one big button: Play, or Update while the files are not the published version;
//                            a settings page (language, how the game opens); never downloads unasked
//   ... --uninstall          removes the game, its shortcuts and its "Installed apps" entry (saves are kept)
// Update protocol, shared with Wildworks.sh: <base>/manifest.txt is "version X" then "sha256 mode path" per file;
// each file is at <base>/objects/<sha256>. A big file also has <base>/parts/<sha256> (made by publish.py): what it is made
// of, piece by piece. The new file is put together from the pieces the old one already has, and only the others are
// downloaded, as ranges of the object. Every piece is checked, and the whole file after it; without a list, or when
// something does not fit, the rest of the file is simply downloaded.
// Every start checks the files themselves, never only "the manifest I saved last time": a saved manifest with no
// files behind it is how 0.2.1 setups ended up with "Wildworks.exe is missing" forever.
// A newer launcher arrives as Launcher\WildworksLauncher.exe with the game's files and takes this one's place (Renew).
// It is told by the version number: raise it in launcher.rc with every change, or nobody gets it.
// Build: Tools\launcher\build.bat      Check: WildworksLauncher.exe --selftest (exit code 0), Tools/launcher/test_update.py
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
#include <aclapi.h>
#include <sddl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <wchar.h>
#include <sys/types.h>
#include <sys/stat.h>

#define APP L"Wildworks"    // the folder, the registry and the files: never changed, or the games people have are lost
#define NAME L"23:16"      // what people read
#define FILE_NAME L"23-16"  // the same where no colon may stand
#define UNINSTALL_KEY L"Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Wildworks"
#define WM_DONE (WM_APP + 1)
#define WM_GAME (WM_APP + 2)
#define WATCH_MS 180000   // so long the launcher stays behind the game, unseen
#define MAX_FILES 4096

// ---------------------------------------------------------------- text (en, az, tr always together)
enum { T_TAG, T_WHERE, T_NEEDS, T_DESKTOP, T_INSTALL, T_CANCEL, T_RETRY, T_CLOSE, T_PLAY, T_CONNECT, T_CHECK, T_GET,
	T_NEW, T_NEW_SIZE, T_UPDATE, T_UPTODATE, T_OFFLINE, T_REPAIR, T_SETTINGS, T_BACK,
	T_S_LANG, T_S_SCREEN, T_S_AFTER, T_S_VERIFY, T_S_FOLDER, T_SCREEN0, T_SCREEN1, T_SCREEN2, T_AFTER0, T_AFTER1, T_E_NET, T_E_LIST, T_E_DISK, T_E_DAMAGED, T_E_START, T_E_BUSY, T_UN_ASK, T_UN_DONE, T_UN_LEFT, T_CHANGE, T_FREE, T_E_ROOM, T_E_FOLDER, T_UN_BUSY, T_FIRST, T_FIRST_SIZE, T_RUNTIME, T_E_ADMIN, T_E_CLOSED, T_COUNT };
static const WCHAR* Text[T_COUNT][3] = {
	{ L"Co-op factory game · test build", L"Birgə oynanan fabrik oyunu · test versiyası", L"Birlikte oynanan fabrika oyunu · test sürümü" },
	{ L"23:16 will be installed here:", L"23:16 bura quraşdırılacaq:", L"23:16 buraya kurulacak:" },
	{ L"Needs an internet connection.", L"İnternet bağlantısı lazımdır.", L"İnternet bağlantısı gerekir." },
	{ L"Create a desktop shortcut", L"Masaüstündə qısayol yarat", L"Masaüstü kısayolu oluştur" },
	{ L"INSTALL", L"QURAŞDIR", L"KUR" },
	{ L"Cancel", L"Ləğv et", L"İptal" },
	{ L"TRY AGAIN", L"YENİDƏN CƏHD ET", L"TEKRAR DENE" },
	{ L"Close", L"Bağla", L"Kapat" },
	{ L"PLAY", L"OYNA", L"OYNA" },
	{ L"Connecting to playmint.tr", L"playmint.tr ilə bağlantı qurulur", L"playmint.tr bağlantısı kuruluyor" },
	{ L"Checking files", L"Fayllar yoxlanılır", L"Dosyalar denetleniyor" },
	{ L"Downloading version %hs", L"Versiya %hs yüklənir", L"Sürüm %hs indiriliyor" },
	{ L"A new version of 23:16 is out", L"23:16-nın yeni versiyası çıxıb", L"23:16'nın yeni sürümü çıktı" },
	{ L"%hs  →  %hs      download: %s", L"%hs  →  %hs      yüklənəcək: %s", L"%hs  →  %hs      indirilecek: %s" },
	{ L"UPDATE", L"GÜNCƏLLƏ", L"GÜNCELLE" },
	{ L"Version %hs is up to date.", L"Versiya %hs · ən son versiyadır.", L"Sürüm %hs · güncel." },
	{ L"No connection: the installed version will open.", L"Bağlantı yoxdur: quraşdırılmış versiya açılacaq.", L"Bağlantı yok: kurulu sürüm açılacak." },
	{ L"Some game files are missing or damaged", L"Bəzi oyun faylları çatışmır və ya zədələnib", L"Bazı oyun dosyaları eksik veya bozuk" },
	{ L"Settings", L"Ayarlar", L"Ayarlar" },
	{ L"BACK", L"GERİ", L"GERİ" },
	{ L"Language", L"Dil", L"Dil" },
	{ L"Display", L"Ekran", L"Ekran" },
	{ L"When the game starts", L"Oyun açılanda", L"Oyun açılınca" },
	{ L"Check the game files", L"Oyun fayllarını yoxla", L"Oyun dosyalarını denetle" },
	{ L"Open the game folder", L"Oyun qovluğunu aç", L"Oyun klasörünü aç" },
	{ L"As set in the game", L"Oyundakı ayar kimi", L"Oyundaki ayar gibi" },
	{ L"Full screen", L"Tam ekran", L"Tam ekran" },
	{ L"Window", L"Pəncərə", L"Pencere" },
	{ L"Close this window", L"Bu pəncərəni bağla", L"Bu pencereyi kapat" },
	{ L"Keep it open", L"Açıq saxla", L"Açık tut" },
	{ L"No connection to playmint.tr. Check your internet and try again.", L"playmint.tr ilə bağlantı yoxdur. İnterneti yoxla və yenidən cəhd et.", L"playmint.tr bağlantısı yok. İnterneti denetle ve tekrar dene." },
	{ L"The update list on the server is not valid. Try again in a few minutes.", L"Serverdəki yeniləmə siyahısı yararsızdır. Bir neçə dəqiqədən sonra yenidən cəhd et.", L"Sunucudaki güncelleme listesi geçersiz. Birkaç dakika sonra tekrar dene." },
	{ L"Cannot write this file. Check free disk space:", L"Bu fayl yazıla bilmir. Diskdə boş yeri yoxla:", L"Bu dosya yazılamıyor. Boş disk alanını denetle:" },
	{ L"A downloaded file arrived damaged three times:", L"Yüklənən fayl üç dəfə zədəli gəldi:", L"İndirilen dosya üç kez bozuk geldi:" },
	{ L"The game did not start. Windows error", L"Oyun açılmadı. Windows xətası", L"Oyun açılmadı. Windows hatası" },
	{ L"Close the running game first, then try again:", L"Əvvəl açıq oyunu bağla, sonra yenidən cəhd et:", L"Önce açık oyunu kapat, sonra tekrar dene:" },
	{ L"Remove 23:16 from this computer?\nYour saves are kept.", L"23:16 bu kompüterdən silinsin?\nYaddaş faylların qalır.", L"23:16 bu bilgisayardan kaldırılsın mı?\nKayıtların kalır." },
	{ L"23:16 was removed.", L"23:16 silindi.", L"23:16 kaldırıldı." },
	{ L"What is in use or is not part of the game was left in:", L"İstifadədə olan və ya oyuna aid olmayan fayllar burada qaldı:", L"Kullanımda olan veya oyuna ait olmayan dosyalar burada kaldı:" },
	{ L"Change", L"Dəyiş", L"Değiştir" },
	{ L"Free space on this disk: %s", L"Bu diskdə boş yer: %s", L"Bu diskte boş alan: %s" },
	{ L"Not enough free space on this disk. Still needed:", L"Bu diskdə boş yer çatmır. Hələ lazımdır:", L"Bu diskte yeterli boş alan yok. Hâlâ gereken:" },
	{ L"23:16 cannot write to this folder. Choose another one:", L"23:16 bu qovluğa yaza bilmir. Başqa qovluq seç:", L"23:16 bu klasöre yazamıyor. Başka bir klasör seç:" },
	{ L"23:16 is running. Close it, then remove it.", L"23:16 açıqdır. Əvvəl onu bağla, sonra sil.", L"23:16 açık. Önce kapat, sonra kaldır." },
	{ L"Install 23:16, version %hs", L"23:16 quraşdır, versiya %hs", L"23:16 kur, sürüm %hs" },
	{ L"download: %s", L"yüklənəcək: %s", L"indirilecek: %s" },
	{ L"Installing Microsoft Visual C++", L"Microsoft Visual C++ quraşdırılır", L"Microsoft Visual C++ kuruluyor" },
	{ L"Windows did not give permission for this folder. Try again and choose Yes, or choose another folder:", L"Windows bu qovluğa icazə vermədi. Yenidən cəhd et və \"Bəli\" seç, ya da başqa qovluq seç:", L"Windows bu klasöre izin vermedi. Tekrar dene ve \"Evet\"i seç ya da başka bir klasör seç:" },
	{ L"The game closed by itself soon after it started. Update the graphics card's driver and try again.", L"Oyun açılandan az sonra öz-özünə bağlandı. Videokartın drayverini yenilə və yenidən cəhd et.", L"Oyun açıldıktan kısa süre sonra kendiliğinden kapandı. Ekran kartı sürücüsünü güncelle ve tekrar dene." },
};
static int Lang;
static const WCHAR* T(int id) { return Text[id][Lang]; }

// ---------------------------------------------------------------- state
typedef struct { unsigned char sum[16]; DWORD len; INT64 at, from; } Part;         // a piece of a big file; from: where the old file has it, -1 nowhere
typedef struct { char sum[65], had[65]; WCHAR path[400]; INT64 size, cost; int need, nparts; Part* parts; } Entry;    // one manifest line; had: the sum of the file on disk; cost: bytes to download
typedef struct { char sum[65]; WCHAR path[400]; INT64 size, mtime; } Known;       // a file this launcher verified before
static Entry Files[MAX_FILES]; static int NFiles;
static Known Seen[MAX_FILES]; static int NSeen;
static char Version[64] = "", OldVersion[64] = "", ManifestText[1 << 20];
static int Agreed;   // the player pressed Update
static int Offline;  // the server did not answer and the installed game stands in
static const char* Base = "https://playmint.tr/game/builds/windows";
static WCHAR Dir[MAX_PATH], Self[MAX_PATH];
static HINTERNET Net;
static FILE* Log;
static HANDLE Game;   // the game this launcher started, for its first minutes

enum { PAGE_WELCOME, PAGE_WORK, PAGE_ERROR, PAGE_READY, PAGE_ASK };
static HWND Wnd; static int Page, SetupMode, Silent, WantDesktop = 1, Hover = -1, Dpi = 96;
static int Opt, OptScreen, OptKeep;   // the settings page is up; display: 0 as the game has it, 1 full screen, 2 window; keep the launcher open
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
static void Full(const WCHAR* rel, WCHAR out[600]) { _snwprintf(out, 599, L"%s\\%s", Dir, rel); out[599] = 0; }
static void Note(const char* f, ...)
{
	if (!Log) return;
	SYSTEMTIME t; GetLocalTime(&t); va_list a; va_start(a, f);
	fprintf(Log, "%02d:%02d:%02d ", t.wHour, t.wMinute, t.wSecond); vfprintf(Log, f, a); fputc('\n', Log); fflush(Log); va_end(a);
}
static void OpenLog(void)   // the starts before this one stay in it: a game that closed at once leaves no other trace
{
	WCHAR p[600]; struct _stat64 s; SYSTEMTIME t; Full(L"launcher.log", p);
	Log = _wfopen(p, !_wstat64(p, &s) && s.st_size < 200000 ? L"ab" : L"wb"); GetLocalTime(&t);
	Note("---- %04d-%02d-%02d", t.wYear, t.wMonth, t.wDay);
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

// launcher.ini beside the game: the launcher's own settings.
static void Options(int save)
{
	WCHAR p[600], v[8]; Full(L"launcher.ini", p);
	if (!save)
	{
		const int lang = GetPrivateProfileIntW(L"Launcher", L"Language", -1, p);
		if (lang >= 0 && lang < 3) Lang = lang;
		OptScreen = GetPrivateProfileIntW(L"Launcher", L"Display", 0, p) % 3u; OptKeep = GetPrivateProfileIntW(L"Launcher", L"KeepOpen", 0, p) != 0;
		return;
	}
	const WCHAR* key[3] = { L"Language", L"Display", L"KeepOpen" }; const int value[3] = { Lang, OptScreen, OptKeep };
	for (int i = 0; i < 3; ++i) { _snwprintf(v, 7, L"%d", value[i]); WritePrivateProfileStringW(L"Launcher", key[i], v, p); }
}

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
	while (NFiles) free(Files[--NFiles].parts);
	Version[0] = 0; int game = 0;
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
static int Have(Entry* e)
{
	WCHAR p[600]; INT64 size, mtime; Full(e->path, p); e->had[0] = 0;
	if (!Stat(p, &size, &mtime)) return 0;
	const Known* k = FindSeen(e->path);
	if (k && k->size == size && k->mtime == mtime) { strcpy(e->had, k->sum); return !strcmp(k->sum, e->sum); }   // known to be another version: no need to read 10 GB to see it
	return Sha256(p, e->had) && !strcmp(e->had, e->sum);
}

static INT64 FreeSpace(void)   // on the disk of the install folder, which may not exist yet
{
	WCHAR p[MAX_PATH]; ULARGE_INTEGER room; wcscpy(p, Dir);
	for (;;)
	{
		if (GetDiskFreeSpaceExW(p, &room, 0, 0)) return (INT64)room.QuadPart;
		if (!PathRemoveFileSpecW(p)) return -1;
	}
}
static void Size(LONGLONG bytes, WCHAR out[32]);

// ---------------------------------------------------------------- network
// Opens a GET of the bytes from `from` up to `to` (0: to the end). length is what the server will still send (-1 unknown).
static HINTERNET Get(const char* url, INT64 from, INT64 to, DWORD* status, INT64* length)
{
	char range[96] = "";
	if (to > 0) sprintf(range, "Range: bytes=%lld-%lld\r\n", from, to - 1); else if (from > 0) sprintf(range, "Range: bytes=%lld-\r\n", from);
	const DWORD flags = INTERNET_FLAG_RELOAD | INTERNET_FLAG_NO_CACHE_WRITE | INTERNET_FLAG_KEEP_CONNECTION | (strncmp(url, "https", 5) ? 0 : INTERNET_FLAG_SECURE);
	HINTERNET h = InternetOpenUrlA(Net, url, range[0] ? range : 0, range[0] ? (DWORD)-1 : 0, flags, 0);
	if (!h) return 0;
	DWORD len = sizeof *status; char size[32] = ""; DWORD sl = sizeof size;
	*status = 0; HttpQueryInfoA(h, HTTP_QUERY_STATUS_CODE | HTTP_QUERY_FLAG_NUMBER, status, &len, 0);
	*length = HttpQueryInfoA(h, HTTP_QUERY_CONTENT_LENGTH, size, &sl, 0) ? _atoi64(size) : -1;
	return h;
}

// How big is it? Asked with a request for its first byte, so that nobody sends 10 GB for an answer. -1: not to be had.
static INT64 AskSize(const char* url)
{
	DWORD status, n; INT64 size; char range[96] = "", *all; DWORD len = sizeof range;
	HINTERNET h = Get(url, 0, 1, &status, &size);
	if (!h) return -1;
	if (status == 206) size = HttpQueryInfoA(h, HTTP_QUERY_CONTENT_RANGE, range, &len, 0) && (all = strchr(range, '/')) != 0 ? _atoi64(all + 1) : -1;
	else if (status != 200) size = -1;
	if (status == 206) InternetReadFile(h, range, 1, &n);   // read to its end, the connection serves the next question too
	InternetCloseHandle(h);
	return size;
}

static int FetchManifest(void)
{
	char url[600]; DWORD status, n; INT64 length; int got = 0;
	sprintf(url, "%s/manifest.txt?t=%lu", Base, GetTickCount()); ManifestText[0] = 0;
	HINTERNET h = Get(url, 0, 0, &status, &length);
	if (!h) return 0;
	while (status == 200 && got < (int)sizeof ManifestText - 1 && InternetReadFile(h, ManifestText + got, sizeof ManifestText - 1 - got, &n) && n) got += n;
	InternetCloseHandle(h); ManifestText[got] = 0;
	return status == 200 && got > 0 && (length < 0 || length == got);
}

// ---------------------------------------------------------------- pieces of a big file
#define PIECED (32 << 20)      // files from this size on may have a list of pieces; publish.py has the same number
#define PIECE_MAX (4 << 20)
#define NEAR_BY (256 << 10)    // two missing stretches closer than this are one request: a request costs more than these bytes

static void Digest16(const void* data, DWORD len, unsigned char out[16])
{
	static BCRYPT_ALG_HANDLE alg; unsigned char d[32];
	if (!alg) BCryptOpenAlgorithmProvider(&alg, BCRYPT_SHA256_ALGORITHM, 0, 0);
	BCRYPT_HASH_HANDLE h; BCryptCreateHash(alg, &h, 0, 0, 0, 0, 0);
	BCryptHashData(h, (PUCHAR)data, len, 0); BCryptFinishHash(h, d, 32, 0); BCryptDestroyHash(h);
	memcpy(out, d, 16);
}

// The list: "WWPARTS1", how many (4 bytes), then for each its length (4 bytes) and the first 16 bytes of its sha256.
static Part* ReadParts(const unsigned char* b, INT64 size, int* count, INT64* whole)
{
	DWORD n; *whole = 0;
	if (size < 12 || memcmp(b, "WWPARTS1", 8)) return 0;
	memcpy(&n, b + 8, 4);
	if (!n || n > 4000000 || size != 12 + 20 * (INT64)n) return 0;
	Part* p = (Part*)malloc(n * sizeof(Part)); if (!p) return 0;
	for (DWORD i = 0; i < n; ++i)
	{
		memcpy(&p[i].len, b + 12 + 20 * (INT64)i, 4); memcpy(p[i].sum, b + 16 + 20 * (INT64)i, 16);
		if (!p[i].len || p[i].len > PIECE_MAX) { free(p); return 0; }
		p[i].at = *whole; p[i].from = -1; *whole += p[i].len;
	}
	*count = (int)n;
	return p;
}
static Part* FetchParts(const char* sum, int* count, INT64* whole)
{
	char url[600]; DWORD status, n; INT64 length; Part* p = 0;
	sprintf(url, "%s/parts/%s", Base, sum);
	HINTERNET h = Get(url, 0, 0, &status, &length);
	if (!h) return 0;
	if (status == 200 && length > 12 && length < (100 << 20))
	{
		unsigned char* b = (unsigned char*)malloc((size_t)length); INT64 got = 0;
		while (b && got < length && !Cancel && InternetReadFile(h, b + got, (DWORD)(length - got), &n) && n) got += n;
		if (b && got == length) p = ReadParts(b, got, count, whole);
		free(b);
	}
	InternetCloseHandle(h);
	return p;
}
static int BySum(const void* a, const void* b) { return memcmp(((const Part*)a)->sum, ((const Part*)b)->sum, 16); }

// From the missing piece i on: the piece after the last one of this request.
static int Stretch(const Entry* e, int i)
{
	int end = i + 1; INT64 between = 0;
	for (int j = i; j < e->nparts; ++j)
		if (e->parts[j].from < 0) { end = j + 1; between = 0; }
		else if ((between += e->parts[j].len) > NEAR_BY) break;
	return end;
}
static int PartAt(const Entry* e, INT64 pos)
{
	int a = 0, b = e->nparts;
	while (a < b) { const int m = (a + b) / 2; if (e->parts[m].at + e->parts[m].len <= pos) a = m + 1; else b = m; }
	return a;
}
// What is still to be downloaded when the first `pos` bytes of the new file are there.
static INT64 Left(Entry* e, INT64 pos)
{
	if (!e->parts) return e->size - pos;
	INT64 sum = 0; int i = PartAt(e, pos);
	if (i < e->nparts && e->parts[i].at < pos) e->parts[i].from = -1;   // begun in the middle: the rest of it can only come from the server
	while (i < e->nparts)
	{
		if (e->parts[i].from >= 0) { ++i; continue; }
		const int end = Stretch(e, i); const INT64 to = end < e->nparts ? e->parts[end].at : e->size;
		sum += to - max(e->parts[i].at, pos); i = end;
	}
	return sum;
}
// Which pieces of the new file does the one on disk have? The lists of both tell, without reading 10 GB of it.
static void Plan(Entry* e)
{
	WCHAR p[600]; INT64 size, mtime, whole; int n = 0, nold = 0, found = 0; Part* old = 0; const Known* k = FindSeen(e->path);
	e->cost = e->size; Full(e->path, p);
	if (e->size < PIECED || !Stat(p, &size, &mtime)) return;
	Part* parts = FetchParts(e->sum, &n, &whole);
	if (!parts || whole != e->size) { free(parts); return; }
	const char* was[3] = { e->had, k ? k->sum : "", e->sum };   // the last: a damaged file of this very version still has most of its pieces
	for (int i = 0; i < 3 && !old && !Cancel; ++i) if (was[i][0]) old = FetchParts(was[i], &nold, &whole);
	if (!old) { free(parts); return; }
	qsort(old, nold, sizeof *old, BySum);
	for (int i = 0; i < n; ++i)
	{
		const Part* o = (const Part*)bsearch(&parts[i], old, nold, sizeof *old, BySum);
		if (o && o->len == parts[i].len && o->at + o->len <= size) { parts[i].from = o->at; ++found; }
	}
	free(old);
	e->parts = parts; e->nparts = n; e->cost = Left(e, 0);
	Note("%ls: %d of %d pieces are here already, %lld of %lld bytes to download", e->path, found, n, e->cost, e->size);
}
// Give up on pieces: the rest of the file comes whole.
static void Whole(Entry* e)
{
	if (!e->parts) return;
	free(e->parts); e->parts = 0; e->nparts = 0;
	InterlockedExchangeAdd64(&TotalBytes, e->size - e->cost); e->cost = e->size;
}
static int ReadAt(HANDLE f, INT64 at, void* buf, DWORD len)
{
	LARGE_INTEGER to; DWORD n; to.QuadPart = at;
	return SetFilePointerEx(f, to, 0, FILE_BEGIN) && ReadFile(f, buf, len, &n, 0) && n == len;
}
// Goes on with <path>.part from its end. The part is always a true beginning of the new file, so a broken try is
// continued by the next one, with pieces or without. 1: all there; 0: the connection broke; -1: cannot write.
static int Assemble(Entry* e, const char* url, const WCHAR* path, const WCHAR* part)
{
	INT64 pos = 0, mtime; int result = 1; DWORD n, wrote, tick = 0; WCHAR s[512]; unsigned char now[16];
	Stat(part, &pos, &mtime); Left(e, pos);
	HANDLE old = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, 0, OPEN_EXISTING, 0, 0);
	HANDLE out = CreateFileW(part, FILE_APPEND_DATA, FILE_SHARE_READ, 0, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
	char* buf = (char*)malloc(PIECE_MAX); const WCHAR* name = wcsrchr(e->path, L'\\'); name = name ? name + 1 : e->path;
	if (out == INVALID_HANDLE_VALUE) result = -1;
	for (int i = PartAt(e, pos); result == 1 && i < e->nparts && !Cancel; )
	{
		Part* p = &e->parts[i];
		if (GetTickCount() - tick > 300) { tick = GetTickCount(); _snwprintf(s, 511, L"%s · %d%%", name, (int)(pos * 100 / e->size)); s[511] = 0; Say(0, s); }
		if (p->from >= 0)
		{
			if (old != INVALID_HANDLE_VALUE && ReadAt(old, p->from, buf, p->len)) Digest16(buf, p->len, now); else memset(now, 0, 16);
			if (memcmp(now, p->sum, 16)) { const INT64 was = Left(e, pos); p->from = -1; const INT64 more = Left(e, pos) - was; e->cost += more; InterlockedExchangeAdd64(&TotalBytes, more); continue; }   // damaged on this disk: download it
			if (!WriteFile(out, buf, p->len, &wrote, 0) || wrote != p->len) { result = -1; break; }
			pos += p->len; ++i; continue;
		}
		const int end = Stretch(e, i); const INT64 to = end < e->nparts ? e->parts[end].at : e->size; DWORD status; INT64 length;
		HINTERNET h = Get(url, pos, to, &status, &length);
		if (!h) { Note("no connection for %ls (%lu)", e->path, GetLastError()); result = 0; break; }
		if (status != 206) { InternetCloseHandle(h); Note("http %lu for a piece of %ls", status, e->path); if (status == 200) Whole(e); result = 0; break; }
		while (pos < to && !Cancel && InternetReadFile(h, buf, (DWORD)min(to - pos, 1 << 18), &n) && n)
		{
			if (!WriteFile(out, buf, n, &wrote, 0) || wrote != n) { result = -1; break; }
			pos += n; InterlockedExchangeAdd64(&DoneBytes, n);
		}
		InternetCloseHandle(h);
		if (result == 1 && pos < to) { if (!Cancel) Note("connection dropped in %ls at %lld", e->path, pos); result = 0; }
		i = end;
	}
	free(buf); if (old != INVALID_HANDLE_VALUE) CloseHandle(old); if (out != INVALID_HANDLE_VALUE) CloseHandle(out);
	return Cancel && result > 0 ? 0 : result;
}

// The unfinished file carries the sum it is to have: the beginning of one version is no beginning of the next.
static void PartName(const Entry* e, WCHAR out[620]) { WCHAR p[600]; Full(e->path, p); _snwprintf(out, 619, L"%s.%.8hs.part", p, e->sum); out[619] = 0; }
static void DropOldParts(const Entry* e)
{
	WCHAR p[620], mine[620], one[620]; WIN32_FIND_DATAW d; Full(e->path, p); PartName(e, mine);
	wcscat(p, L".*part"); HANDLE h = FindFirstFileW(p, &d);
	if (h == INVALID_HANDLE_VALUE) return;
	PathRemoveFileSpecW(p);
	do { _snwprintf(one, 619, L"%s\\%s", p, d.cFileName); one[619] = 0; if (_wcsicmp(one, mine)) DeleteFileW(one); } while (FindNextFileW(h, &d));
	FindClose(h);
}

// Downloads one file into <path>.<sum>.part (continuing a part left by an earlier try), checks it, then moves it into place.
// While it lies there, some files are of the new version and some of the old: such a game is not offered without the server.
static void Halfway(int on)
{
	WCHAR p[600]; Full(L".updating", p);
	if (!on) { DeleteFileW(p); return; }
	HANDLE f = CreateFileW(p, GENERIC_WRITE, 0, 0, OPEN_ALWAYS, FILE_ATTRIBUTE_HIDDEN, 0);
	if (f != INVALID_HANDLE_VALUE) CloseHandle(f);
}
static int Fetch(Entry* e)
{
	WCHAR path[600], part[620]; char url[600], now[65]; int damaged = 0;
	Full(e->path, path); PartName(e, part); MakeDirsFor(path);
	sprintf(url, "%s/objects/%s", Base, e->sum);
	const LONGLONG before = DoneBytes; LONGLONG reached = -1;
	for (int tries = 0; tries < 6 && !Cancel; ++tries)
	{
		INT64 have = 0, mtime, length; DWORD status, n, wrote;
		Stat(part, &have, &mtime);
		if (e->size > 0 && have > e->size) { DeleteFileW(part); have = 0; }
		InterlockedExchange64(&DoneBytes, before + e->cost - Left(e, have));
		if (have > reached + (1 << 20)) tries = 0;   // it does get on: a weak connection may drop as often as it likes
		reached = have;
		if (e->parts && have < e->size)
		{
			const int all = Assemble(e, url, path, part);
			if (all < 0) return Fail(T_E_DISK, path, 0);
			if (!all) { if (!Cancel) Sleep(1000); continue; }
			Stat(part, &have, &mtime);
		}
		if (!(e->size > 0 && have == e->size))
		{
			HINTERNET h = Get(url, have, 0, &status, &length);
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
		if (e->size > (256 << 20)) Say(T(T_CHECK), wcsrchr(path, L'\\') + 1);
		if (Sha256(part, now) && !strcmp(now, e->sum))
		{
			if (!MoveFileExW(part, path, MOVEFILE_REPLACE_EXISTING)) return Fail(T_E_BUSY, path, 0);
			Halfway(1); Remember(e); SaveSeen();
			return 1;
		}
		if (Cancel) return 0;
		Note("damaged download of %ls (%s)", e->path, now); DeleteFileW(part);
		Whole(e); reached = -1;
		if (++damaged == 3) return Fail(T_E_DAMAGED, e->path, 0);
	}
	return Cancel ? 0 : Fail(T_E_NET, 0, 0);
}

static int Installed(void)
{
	WCHAR p[600]; INT64 a, b; Full(L"Wildworks.exe", p);
	if (!Stat(p, &a, &b) || !FindSeen(L"Wildworks.exe")) return 0;
	Full(L".updating", p); return GetFileAttributesW(p) == INVALID_FILE_ATTRIBUTES;
}

static UINT64 FileVersion(const WCHAR* path)   // 0 when it has none
{
	DWORD none, n = GetFileVersionInfoSizeW(path, &none); UINT64 v = 0; VS_FIXEDFILEINFO* i; UINT len;
	void* b = n ? malloc(n) : 0;
	if (b && GetFileVersionInfoW(path, 0, n, b) && VerQueryValueW(b, L"\\", (void**)&i, &len)) v = (UINT64)i->dwFileVersionMS << 32 | i->dwFileVersionLS;
	free(b);
	return v;
}
// A newer launcher came with the game: it takes this one's place and is there the next time. A running program can be renamed.
static void Renew(void)
{
	WCHAR from[600], to[600], old[600];
	Full(L"Launcher\\WildworksLauncher.exe", from); Full(L"WildworksLauncher.exe", to); Full(L"WildworksLauncher.old", old);
	if (FileVersion(from) <= FileVersion(to)) return;
	if (!MoveFileExW(to, old, MOVEFILE_REPLACE_EXISTING)) return;
	if (CopyFileW(from, to, FALSE)) Note("new launcher"); else { MoveFileExW(old, to, MOVEFILE_REPLACE_EXISTING); Note("new launcher: not copied"); }
}
// Runs a program with administrator rights and waits for it. Windows shows its question itself.
static int RunAs(const WCHAR* exe, const WCHAR* args, int show, DWORD* code)
{
	SHELLEXECUTEINFOW x = { sizeof x }; x.fMask = SEE_MASK_NOCLOSEPROCESS | SEE_MASK_NOASYNC; x.hwnd = Wnd; x.lpVerb = L"runas"; x.lpFile = exe; x.lpParameters = args; x.nShow = show;
	if (!ShellExecuteExW(&x) || !x.hProcess) return 0;
	WaitForSingleObject(x.hProcess, INFINITE); GetExitCodeProcess(x.hProcess, code); CloseHandle(x.hProcess);
	return 1;
}
// The Microsoft Visual C++ package the game needs comes with its files. When it is refused here, Wildworks.exe asks again by itself.
static void Runtime(void)
{
	static const WCHAR* name[4] = { L"Installed", L"Major", L"Minor", L"Bld" }; DWORD v[4] = { 0 }, code = 0, n; WCHAR p[600];
	Full(L"Engine\\Extras\\Redist\\en-us\\vc_redist.x64.exe", p);
	const UINT64 want = FileVersion(p) >> 16;   // major, minor, build
	if (!want) return;
	for (int i = 0; i < 4; ++i) { n = 4; RegGetValueW(HKEY_LOCAL_MACHINE, L"SOFTWARE\\Microsoft\\VisualStudio\\14.0\\VC\\Runtimes\\x64", name[i], RRF_RT_REG_DWORD, 0, &v[i], &n); }
	if (v[0] && ((UINT64)v[1] << 32 | v[2] << 16 | v[3]) >= want) return;
	Say(T(T_RUNTIME), 0); CoInitialize(0);
	if (RunAs(p, L"/install /passive /norestart", SW_SHOWNORMAL, &code)) Note("Visual C++ installed: %lu", code); else Note("Visual C++ not installed: %lu", GetLastError());
	CoUninitialize();
}

static void Register(void);
// Returns 1 when the install matches the published version, or when the server cannot be reached but a game is installed;
// 2 when a newer version is out and the player has not agreed to download it yet (the launcher never updates unasked).
static int Running(const WCHAR* dir);
static int Update(void)
{
	WCHAR text[300];
	LoadSeen(); Offline = 0;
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
		if (Installed()) { Note("offline: the installed version stands in"); Offline = 1; return 1; }
		return Fail(ManifestText[0] ? T_E_LIST : T_E_NET, 0, 0);
	}
	Say(T(T_CHECK), 0);
	int need = 0;
	for (int i = 0; i < NFiles && !Cancel; ++i) if ((Files[i].need = !Have(&Files[i])) != 0) ++need; else Remember(&Files[i]);
	if (Cancel) return 0;
	Note("version %s: %d files, %d to download", Version, NFiles, need);
	if (need)
	{
		LONGLONG total = 0, disk = 0;
		for (int i = 0; i < NFiles && !Cancel; ++i) if (Files[i].need)   // ask for each size first, so the bar shows real bytes
		{
			char url[600]; sprintf(url, "%s/objects/%s", Base, Files[i].sum);
			if ((Files[i].size = AskSize(url)) < 0) { for (int j = 0; j < NFiles; ++j) { free(Files[j].parts); Files[j].parts = 0; Files[j].size = Files[j].cost = 0; } total = -1; break; }
			Plan(&Files[i]); total += Files[i].cost; disk += Files[i].size;
		}
		InterlockedExchange64(&DoneBytes, 0); InterlockedExchange64(&TotalBytes, total > 0 ? total : 0);
		if (Cancel) return 0;
		// Downloading is the player's call: the button reads Update until they press it.
		if (!SetupMode && !Agreed) { Note("version %s over %s: waiting for the player", Version, OldVersion); return 2; }
		{   // parts of an earlier try are already on the disk
			INT64 have = 0, size, mtime; WCHAR p[620], more[32];
			for (int i = 0; i < NFiles; ++i) if (Files[i].need) { DropOldParts(&Files[i]); PartName(&Files[i], p); if (Stat(p, &size, &mtime)) have += size; }
			const INT64 room = FreeSpace(), want = disk - have + (200 << 20);
			if (total > 0 && room >= 0 && room < want) { Size(want - room, more); return Fail(T_E_ROOM, more, 0); }
		}
		if (Running(Dir)) return Fail(T_E_BUSY, NAME, 0);   // before the first file is changed, not in the middle
		_snwprintf(text, 299, T(T_GET), Version); Say(text, 0);
		int done = 0;
		for (int i = 0; i < NFiles; ++i) if (Files[i].need)
		{
			if (Cancel) return 0;
			const WCHAR* name = wcsrchr(Files[i].path, L'\\'); Say(text, name ? name + 1 : Files[i].path);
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
	Halfway(0);
	Full(L".manifest.new", p); DeleteFileW(p);   // left by the 0.2.1 launcher
	Renew();
	if (need || SetupMode) Runtime();
	Register();
	return 1;
}

// The game writes a diary of its own (Saved\Logs), but one that closes before it has begun that tells nobody why. So its first minutes are watched from here.
static DWORD WINAPI Watch(void* unused)
{
	DWORD code = 0; const ULONGLONG from = GetTickCount64(); const int over = WaitForSingleObject(Game, WATCH_MS) == WAIT_OBJECT_0; (void)unused;
	if (over) { GetExitCodeProcess(Game, &code); Note("the game ended after %lu s, code 0x%08lx", (DWORD)((GetTickCount64() - from) / 1000), code); }
	else Note("the game has run for %d s", WATCH_MS / 1000);
	PostMessageW(Wnd, WM_GAME, code, 0);
	return 0;
}
static int StartGame(void)
{
	WCHAR exe[600], cmd[700]; STARTUPINFOW si = { sizeof si }; PROCESS_INFORMATION pi; Full(L"Wildworks.exe", exe);
	_snwprintf(cmd, 699, L"\"%s\"%s", exe, OptScreen == 1 ? L" -fullscreen" : OptScreen == 2 ? L" -windowed" : L""); cmd[699] = 0;
	Note("starting %ls", cmd);
	if (_wgetenv(L"WW_NO_RUN")) return 1;
	if (!CreateProcessW(exe, cmd, 0, 0, FALSE, 0, 0, Dir, &si, &pi)) return Fail(T_E_START, exe, GetLastError());
	CloseHandle(pi.hThread);
	if (Game) CloseHandle(pi.hProcess);   // a second one beside the first is not watched
	else { Game = pi.hProcess; CloseHandle(CreateThread(0, 0, Watch, 0, 0, 0)); }
	return 1;
}

static DWORD WINAPI Work(void* unused)
{
	(void)unused;
	PostMessageW(Wnd, WM_DONE, Update(), 0);
	return 0;
}

// ---------------------------------------------------------------- install / uninstall
static void Shortcut(int folder, const WCHAR* exe, int make)
{
	WCHAR where[MAX_PATH]; IShellLinkW* link; IPersistFile* file;
	if (FAILED(SHGetFolderPathW(0, folder, 0, 0, where))) return;
	WCHAR* end = where + wcslen(where);
	wcscpy(end, L"\\" APP L".lnk"); DeleteFileW(where);   // of the time before the new name
	wcscpy(end, L"\\" FILE_NAME L".lnk");
	if (!make) { DeleteFileW(where); return; }
	if (FAILED(CoCreateInstance(&CLSID_ShellLink, 0, CLSCTX_INPROC_SERVER, &IID_IShellLinkW, (void**)&link))) return;
	IShellLinkW_SetPath(link, exe); IShellLinkW_SetWorkingDirectory(link, Dir); IShellLinkW_SetIconLocation(link, exe, 0);
	IShellLinkW_SetDescription(link, NAME);
	if (SUCCEEDED(IShellLinkW_QueryInterface(link, &IID_IPersistFile, (void**)&file))) { IPersistFile_Save(file, where, TRUE); IPersistFile_Release(file); }
	IShellLinkW_Release(link);
}

// Somebody who installed the game before it had this name: the shortcut that leads to this launcher gets the name, and stays where it lies.
static void NewName(int folder)
{
	WCHAR where[MAX_PATH] = { 0 }, old[MAX_PATH + 20] = { 0 }, now[MAX_PATH + 20] = { 0 }, leads[MAX_PATH] = { 0 }; IShellLinkW* link; IPersistFile* file;
	if (FAILED(SHGetFolderPathW(0, folder, 0, 0, where))) return;
	_snwprintf(old, MAX_PATH + 19, L"%s\\" APP L".lnk", where); _snwprintf(now, MAX_PATH + 19, L"%s\\" FILE_NAME L".lnk", where);
	if (GetFileAttributesW(old) == INVALID_FILE_ATTRIBUTES) return;
	if (FAILED(CoCreateInstance(&CLSID_ShellLink, 0, CLSCTX_INPROC_SERVER, &IID_IShellLinkW, (void**)&link))) return;
	if (SUCCEEDED(IShellLinkW_QueryInterface(link, &IID_IPersistFile, (void**)&file)))
	{
		if (SUCCEEDED(IPersistFile_Load(file, old, STGM_READ))) IShellLinkW_GetPath(link, leads, MAX_PATH, 0, 0);
		IPersistFile_Release(file);
	}
	IShellLinkW_Release(link);
	if (!_wcsicmp(leads, Self) && MoveFileExW(old, now, MOVEFILE_REPLACE_EXISTING)) Note("the shortcut has the new name");
}

// The "Installed apps" entry. Written at install and again after each update, so the version shown there is true.
static void Register(void)
{
	HKEY k; WCHAR exe[600], s[700]; DWORD one = 1, kb = 0;
	if (!SetupMode)   // a copied folder is not an install, and must not take the entry of the one there is
	{
		WCHAR was[MAX_PATH]; DWORD n = sizeof was;
		if (RegGetValueW(HKEY_CURRENT_USER, UNINSTALL_KEY, L"InstallLocation", RRF_RT_REG_SZ, 0, was, &n)) return;
		if (_wcsicmp(was, Dir) && GetFileAttributesW(was) != INVALID_FILE_ATTRIBUTES) return;   // one whose folder is gone is put right
	}
	if (RegCreateKeyExW(HKEY_CURRENT_USER, UNINSTALL_KEY, 0, 0, 0, KEY_SET_VALUE, 0, &k, 0)) return;
	Full(L"WildworksLauncher.exe", exe);
	for (int i = 0; i < NSeen; ++i) kb += (DWORD)(Seen[i].size / 1024);
	#define STR(name, value) RegSetValueExW(k, name, 0, REG_SZ, (const BYTE*)(value), (DWORD)(wcslen(value) + 1) * sizeof(WCHAR))
	STR(L"DisplayName", NAME); STR(L"DisplayIcon", exe); STR(L"Publisher", L"Playmint"); STR(L"InstallLocation", Dir);
	STR(L"URLInfoAbout", L"https://playmint.tr/game/");
	_snwprintf(s, 699, L"\"%s\" --uninstall", exe); STR(L"UninstallString", s);
	if (Version[0]) { _snwprintf(s, 699, L"%hs", Version); STR(L"DisplayVersion", s); }
	RegSetValueExW(k, L"NoModify", 0, REG_DWORD, (const BYTE*)&one, 4); RegSetValueExW(k, L"NoRepair", 0, REG_DWORD, (const BYTE*)&one, 4);
	if (kb) RegSetValueExW(k, L"EstimatedSize", 0, REG_DWORD, (const BYTE*)&kb, 4);
	RegCloseKey(k);
}

// The folder the game goes to: always one of its own, because uninstalling removes the whole of it.
// A folder of that name which holds something and not this game is somebody else's: the game gets one of its own inside it.
static int Foreign(const WCHAR* dir)
{
	static const WCHAR* ours[] = { L"WildworksLauncher.exe", L"installed.txt", L"launcher.log" };
	WCHAR p[MAX_PATH + 40]; WIN32_FIND_DATAW d; int any = 0;
	for (int i = 0; i < 3; ++i) { _snwprintf(p, MAX_PATH + 39, L"%s\\%s", dir, ours[i]); if (GetFileAttributesW(p) != INVALID_FILE_ATTRIBUTES) return 0; }
	_snwprintf(p, MAX_PATH + 39, L"%s\\*", dir); HANDLE h = FindFirstFileW(p, &d);
	if (h == INVALID_HANDLE_VALUE) return 0;
	do any |= wcscmp(d.cFileName, L".") && wcscmp(d.cFileName, L".."); while (!any && FindNextFileW(h, &d));
	FindClose(h);
	return any;
}
static void UseFolder(const WCHAR* p)
{
	WCHAR own[MAX_PATH]; const WCHAR* leaf;
	if (wcslen(p) > 180) return;   // the game's own paths are long, and 260 is the end of them
	wcscpy(own, p); PathRemoveBackslashW(own); leaf = PathFindFileNameW(own);
	if (_wcsicmp(leaf, APP)) { PathAddBackslashW(own); wcscat(own, APP); }
	while (Foreign(own) && wcslen(own) < 200) { PathAddBackslashW(own); wcscat(own, APP); }
	wcscpy(Dir, own);
}
static void PickFolder(void)
{
	IFileOpenDialog* d; IShellItem* item; WCHAR* path; DWORD o;
	if (FAILED(CoCreateInstance(&CLSID_FileOpenDialog, 0, CLSCTX_INPROC_SERVER, &IID_IFileOpenDialog, (void**)&d))) return;
	IFileOpenDialog_GetOptions(d, &o); IFileOpenDialog_SetOptions(d, o | FOS_PICKFOLDERS | FOS_FORCEFILESYSTEM);
	if (SUCCEEDED(IFileOpenDialog_Show(d, Wnd)) && SUCCEEDED(IFileOpenDialog_GetResult(d, &item)))
	{
		if (SUCCEEDED(IShellItem_GetDisplayName(item, SIGDN_FILESYSPATH, &path))) { UseFolder(path); CoTaskMemFree(path); }
		IShellItem_Release(item);
	}
	IFileOpenDialog_Release(d);
}

// Is the game of this folder open? Its program file cannot be opened for writing while it runs.
static int Running(const WCHAR* dir)
{
	static const WCHAR* exe[] = { L"Wildworks.exe", L"Wildworks\\Binaries\\Win64\\Wildworks-Win64-Shipping.exe", L"Wildworks\\Binaries\\Win64\\Wildworks.exe" };
	for (int i = 0; i < 3; ++i)
	{
		WCHAR p[600]; _snwprintf(p, 599, L"%s\\%s", dir, exe[i]); p[599] = 0;
		HANDLE f = CreateFileW(p, GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, 0, OPEN_EXISTING, 0, 0);
		if (f != INVALID_HANDLE_VALUE) CloseHandle(f);
		else if (GetLastError() == ERROR_SHARING_VIOLATION || GetLastError() == ERROR_USER_MAPPED_FILE) return 1;
	}
	return 0;
}

static int Writable(void)
{
	WCHAR p[600]; Full(L"write.tmp", p);
	HANDLE f = CreateFileW(p, GENERIC_WRITE, 0, 0, CREATE_ALWAYS, FILE_FLAG_DELETE_ON_CLOSE, 0);
	if (f == INVALID_HANDLE_VALUE) return 0;
	CloseHandle(f);
	return 1;
}
// "--make-folder <dir> <sid>", with administrator rights: makes the game's folder in a place like Program Files and lets
// this one player change it, so that no later update has to ask. Only for a folder of our own: new, empty or an install.
static int MakeFolder(const WCHAR* dir, const WCHAR* who)
{
	WCHAR p[MAX_PATH + 40]; PSID sid; PACL was, acl; PSECURITY_DESCRIPTOR sd; EXPLICIT_ACCESSW a = { 0 };
	if (wcslen(dir) > 200 || PathIsRelativeW(dir) || _wcsicmp(PathFindFileNameW(dir), APP) || !ConvertStringSidToSidW(who, &sid)) return 1;
	_snwprintf(p, MAX_PATH + 39, L"%s\\", dir); MakeDirsFor(p);
	const DWORD is = GetFileAttributesW(dir);
	_snwprintf(p, MAX_PATH + 39, L"%s\\WildworksLauncher.exe", dir);
	if (is == INVALID_FILE_ATTRIBUTES || (is & FILE_ATTRIBUTE_REPARSE_POINT) || (!PathIsDirectoryEmptyW(dir) && GetFileAttributesW(p) == INVALID_FILE_ATTRIBUTES)) return 2;
	if (GetNamedSecurityInfoW((WCHAR*)dir, SE_FILE_OBJECT, DACL_SECURITY_INFORMATION, 0, 0, &was, 0, &sd)) return 3;
	a.grfAccessPermissions = FILE_GENERIC_READ | FILE_GENERIC_WRITE | FILE_GENERIC_EXECUTE | DELETE; a.grfAccessMode = GRANT_ACCESS;
	a.grfInheritance = SUB_CONTAINERS_AND_OBJECTS_INHERIT; a.Trustee.TrusteeForm = TRUSTEE_IS_SID; a.Trustee.ptstrName = (WCHAR*)sid;
	if (SetEntriesInAclW(1, &a, was, &acl)) return 4;
	return SetNamedSecurityInfoW((WCHAR*)dir, SE_FILE_OBJECT, DACL_SECURITY_INFORMATION, 0, 0, acl, 0) ? 5 : 0;
}
static int AskFolder(void)
{
	HANDLE t; char b[256]; DWORD n, code = 1; WCHAR* sid; WCHAR args[700];
	if (!OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &t)) return 0;
	const int ok = GetTokenInformation(t, TokenUser, b, sizeof b, &n) && ConvertSidToStringSidW(((TOKEN_USER*)b)->User.Sid, &sid);
	CloseHandle(t); if (!ok) return 0;
	_snwprintf(args, 699, L"--make-folder \"%s\" %s", Dir, sid); args[699] = 0; LocalFree(sid);
	return RunAs(Self, args, SW_HIDE, &code) && !code;
}

static int Install(void)
{
	WCHAR exe[600], parent[MAX_PATH];
	_snwprintf(parent, MAX_PATH - 1, L"%s\\", Dir); MakeDirsFor(parent);
	Full(L"WildworksLauncher.exe", exe);
	if (!Writable() && !(AskFolder() && Writable())) return Fail(T_E_ADMIN, Dir, 0);
	if (GetFileAttributesW(Dir) == INVALID_FILE_ATTRIBUTES) return Fail(T_E_FOLDER, Dir, 0);
	if (!Log) OpenLog();
	if (_wcsicmp(Self, exe) && !CopyFileW(Self, exe, FALSE) && GetLastError() != ERROR_SHARING_VIOLATION) return Fail(GetLastError() == ERROR_ACCESS_DENIED ? T_E_FOLDER : T_E_DISK, Dir, 0);
	Shortcut(CSIDL_PROGRAMS, exe, 1); Shortcut(CSIDL_DESKTOPDIRECTORY, exe, WantDesktop);
	Register();
	return 1;
}

// Windows cannot delete a running program, so "--uninstall" hands over to a copy of itself in %TEMP%.
// Only what the game brought is taken away: its files by the two lists, and folders that are empty then. Whatever else lies there stays.
static int Drop(const WCHAR* rel)   // 1: it is gone
{
	static Entry e; WCHAR p[600]; Full(rel, p); wcscpy(e.path, rel); DropOldParts(&e);
	if (DeleteFileW(p) || GetFileAttributesW(p) == INVALID_FILE_ATTRIBUTES) return 1;
	SetFileAttributesW(p, FILE_ATTRIBUTE_NORMAL);
	return DeleteFileW(p);
}
static void DropFolders(const WCHAR* rel)   // the empty ones above a file
{
	WCHAR d[400], p[600], *cut; wcscpy(d, rel);
	while ((cut = wcsrchr(d, L'\\')) != 0) { *cut = 0; Full(d, p); RemoveDirectoryW(p); }
}
static int DropGame(void)   // how many of its files could not be taken away yet
{
	static const WCHAR* own[] = { L"WildworksLauncher.exe", L"WildworksLauncher.old", L"installed.txt", L"manifest.txt", L".manifest.new", L".updating", L"launcher.ini", L"launcher.log" };
	int left = 0;
	for (int i = 0; i < NSeen; ++i) left += !Drop(Seen[i].path);
	for (int i = 0; i < NFiles; ++i) left += !Drop(Files[i].path);
	if (left) return left;
	for (int i = 0; i < 8; ++i) left += !Drop(own[i]);
	for (int i = 0; i < NSeen; ++i) DropFolders(Seen[i].path);
	for (int i = 0; i < NFiles; ++i) DropFolders(Files[i].path);
	RemoveDirectoryW(Dir);
	return left;
}
static int Uninstall(const WCHAR* dir)
{
	WCHAR temp[MAX_PATH], cmd[900], probe[MAX_PATH + 40]; STARTUPINFOW si = { sizeof si }; PROCESS_INFORMATION pi;
	if (!dir)
	{
		if (Running(Dir)) { MessageBoxW(0, T(T_UN_BUSY), NAME, MB_OK | MB_ICONWARNING); return 0; }
		if (MessageBoxW(0, T(T_UN_ASK), NAME, MB_YESNO | MB_ICONQUESTION | MB_DEFBUTTON2) != IDYES) return 0;
		GetTempPathW(MAX_PATH - 30, temp); wcscat(temp, L"WildworksUninstall.exe");
		if (!CopyFileW(Self, temp, FALSE)) return 1;
		_snwprintf(cmd, 899, L"\"%s\" --uninstall-from \"%s\"", temp, Dir);
		if (CreateProcessW(temp, cmd, 0, 0, FALSE, 0, 0, 0, &si, &pi)) { CloseHandle(pi.hThread); CloseHandle(pi.hProcess); }
		return 0;
	}
	// Refuse anything that is not a Wildworks install folder.
	_snwprintf(probe, MAX_PATH + 39, L"%s\\WildworksLauncher.exe", dir);
	const WCHAR* leaf = wcsrchr(dir, L'\\');
	if (!leaf || _wcsicmp(leaf, L"\\Wildworks") || GetFileAttributesW(probe) == INVALID_FILE_ATTRIBUTES) return 1;
	wcscpy(Dir, dir);
	Shortcut(CSIDL_PROGRAMS, 0, 0); Shortcut(CSIDL_DESKTOPDIRECTORY, 0, 0);
	RegDeleteKeyW(HKEY_CURRENT_USER, UNINSTALL_KEY);
	LoadSeen();
	{ WCHAR p[600]; Full(L"manifest.txt", p); FILE* f = _wfopen(p, L"rb"); if (f) { ManifestText[fread(ManifestText, 1, sizeof ManifestText - 1, f)] = 0; fclose(f); if (Parse(ManifestText) < 0) NFiles = 0; } }
	for (int i = 0; i < 20; ++i) { Sleep(250); if (!DropGame()) break; }
	if (_wgetenv(L"WW_NO_RUN")) return 0;
	if (GetFileAttributesW(dir) == INVALID_FILE_ATTRIBUTES) MessageBoxW(0, T(T_UN_DONE), NAME, MB_OK | MB_ICONINFORMATION);
	else { _snwprintf(cmd, 899, L"%s\n%s", T(T_UN_LEFT), dir); MessageBoxW(0, cmd, NAME, MB_OK | MB_ICONWARNING); }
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
#define W 880
#define H 500
#define BAR 104   // the strip along the bottom: status on the left, the one big button on the right
static int S(int v) { return MulDiv(v, Dpi, 96); }
static int Sd(double v) { return (int)(v * Dpi / 96.0); }
enum { B_MAIN, B_SIDE, B_CHECK, B_GEAR, B_WHERE, B_ROW, B_COUNT = B_ROW + 5 };
static RECT Hit[B_COUNT];
static ULONGLONG Born;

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
static void Button(HDC dc, int id, const WCHAR* s, int x, int y, int w, int h, int primary)
{
	SetRect(&Hit[id], S(x), S(y), S(x + w), S(y + h));
	if (primary) Fill(dc, x, y, w, h, Hover == id ? RGB(0xFF, 0xA2, 0x5C) : EMBER);
	else { Fill(dc, x, y, w, h, LINE); Fill(dc, x + 2, y + 2, w - 4, h - 4, Hover == id ? SLATE : INK); }
	Label(dc, s, x, y, w, h, primary ? 18 : 14, primary ? 700 : 400, primary ? ON_EMBER : BONE, DT_CENTER | DT_VCENTER | DT_SINGLELINE);
}
static void Size(LONGLONG bytes, WCHAR out[32])
{
	if (bytes >= 1 << 30) _snwprintf(out, 31, L"%.2f GB", bytes / 1073741824.0); else _snwprintf(out, 31, L"%.0f MB", bytes / 1048576.0);
}

// The picture behind everything: dusk over three rows of firs drifting past, with sparks rising. Drawn, not shipped.
static double Frac(unsigned n) { n ^= n >> 15; n *= 0x2C1B3C6Du; n ^= n >> 12; n *= 0x297A2D39u; n ^= n >> 15; return (n & 0xFFFF) / 65536.0; }
static COLORREF Mix(COLORREF a, COLORREF b, double k)
{
	return RGB(GetRValue(a) + (GetRValue(b) - GetRValue(a)) * k, GetGValue(a) + (GetGValue(b) - GetGValue(a)) * k, GetBValue(a) + (GetBValue(b) - GetBValue(a)) * k);
}
static void Grad(HDC dc, int y0, int y1, COLORREF a, COLORREF b)
{
	TRIVERTEX v[2] = { { 0, S(y0), (COLOR16)(GetRValue(a) << 8), (COLOR16)(GetGValue(a) << 8), (COLOR16)(GetBValue(a) << 8), 0 },
		{ S(W), S(y1), (COLOR16)(GetRValue(b) << 8), (COLOR16)(GetGValue(b) << 8), (COLOR16)(GetBValue(b) << 8), 0 } };
	GRADIENT_RECT r = { 0, 1 }; GradientFill(dc, v, 2, &r, 1, GRADIENT_FILL_RECT_V);
}
static void Scene(HDC dc, double t)
{
	static const COLORREF tone[3] = { RGB(0x1B, 0x30, 0x35), RGB(0x10, 0x1D, 0x21), RGB(0x08, 0x0E, 0x11) };
	const COLORREF dusk = RGB(0x13, 0x25, 0x2C);
	const int ground = H - BAR;
	Grad(dc, 0, 230, RGB(0x06, 0x0B, 0x0E), dusk); Grad(dc, 230, ground, dusk, RGB(0x7A, 0x42, 0x24));
	HGDIOBJ pen = SelectObject(dc, GetStockObject(NULL_PEN));
	for (int l = 0; l < 3; ++l)   // far to near: bigger, darker, faster
	{
		const double gap = 44 + 30 * l, tall = 110 + 70 * l, off = t * (5 + 9 * l), base = ground - 46 + 24 * l;
		HBRUSH b = CreateSolidBrush(tone[l]); HGDIOBJ old = SelectObject(dc, b);
		for (int i = (int)floor(off / gap) - 1; i * gap - off < W + gap; ++i)
		{
			const unsigned seed = (unsigned)i * 7919u + l * 104729u;
			const double x = i * gap - off + Frac(seed) * gap * .5, h = tall * (.6 + .6 * Frac(seed + 1)), w = h * .34;
			for (int k = 0; k < 3; ++k)   // a fir is three tiers
			{
				const double top = base - h + h * .26 * k, bottom = base - h + h * (.48 + .26 * k), half = w * (.42 + .29 * k);
				POINT p[3] = { { Sd(x), Sd(top) }, { Sd(x - half), Sd(bottom) }, { Sd(x + half), Sd(bottom) } };
				Polygon(dc, p, 3);
			}
		}
		SelectObject(dc, old); DeleteObject(b);
		if (base < ground) Fill(dc, 0, (int)base - 1, W, ground - (int)base + 1, tone[l]);
	}
	SelectObject(dc, pen);
	for (int i = 0; i < 46; ++i)
	{
		const double life = 7 + 9 * Frac(i * 31 + 5), clock = t + life * Frac(i * 31 + 6), age = fmod(clock, life) / life;
		const double x = W * Frac(i * 131 + (unsigned)(clock / life) * 977) + sin(t * .7 + i) * 18 + age * 30, y = ground - age * ground * .9;
		const double glow = (1 - age) * (.6 + .4 * sin(t * 5 + i * 1.7));
		const int px = Sd(1.6 + i % 3);
		RECT r = { Sd(x), Sd(y), Sd(x) + px, Sd(y) + px }; HBRUSH b = CreateSolidBrush(Mix(dusk, RGB(0xFF, 0xB4, 0x64), glow));
		if (glow > .05) FillRect(dc, &r, b);
		DeleteObject(b);
	}
}

static void Paint(HDC dc)
{
	static const WCHAR* LangName[3] = { L"English", L"Azərbaycanca", L"Türkçe" };
	WCHAR status[256], detail[512], error[768], s[900], a[32], b[32];
	EnterCriticalSection(&Lock); wcscpy(status, Status); wcscpy(detail, Detail); wcscpy(error, ErrorText); LeaveCriticalSection(&Lock);
	const int bar = H - BAR, left = 40, bw = 220, bh = 52, bx = W - 40 - bw, by = bar + 26, sw = 120, sx = bx - 12 - sw, wide = bx - left - 24;
	Scene(dc, (GetTickCount64() - Born) / 1000.0);
	Fill(dc, 0, bar, W, BAR, INK); Fill(dc, 0, bar, W, 2, LINE);
	DrawIconEx(dc, S(40), S(32), (HICON)LoadImageW(GetModuleHandleW(0), MAKEINTRESOURCEW(1), IMAGE_ICON, S(56), S(56), LR_SHARED), S(56), S(56), 0, 0, DI_NORMAL);
	Label(dc, NAME, 112, 28, 500, 44, 34, 700, BONE, DT_SINGLELINE);
	Label(dc, T(T_TAG), 114, 72, 500, 20, 13, 400, MIST, DT_SINGLELINE);
	for (int i = 0; i < B_COUNT; ++i) SetRectEmpty(&Hit[i]);
	if (Opt)
	{
		const int px = 200, py = 112, pw = W - 400, rh = 42;
		const WCHAR* value[5] = { LangName[Lang], T(T_SCREEN0 + OptScreen), T(T_AFTER0 + OptKeep), L"›", L"›" };
		Fill(dc, px, py, pw, 66 + 5 * rh, LINE); Fill(dc, px + 2, py + 2, pw - 4, 62 + 5 * rh, INK);
		Label(dc, T(T_SETTINGS), px + 24, py + 14, 300, 28, 19, 600, BONE, DT_SINGLELINE);
		for (int i = 0; i < 5; ++i)
		{
			const int y = py + 54 + i * rh;
			SetRect(&Hit[B_ROW + i], S(px + 2), S(y), S(px + pw - 2), S(y + rh));
			if (Hover == B_ROW + i) Fill(dc, px + 2, y, pw - 4, rh, SLATE);
			Label(dc, T(T_S_LANG + i), px + 24, y, 240, rh, 14, 400, BONE, DT_SINGLELINE | DT_VCENTER);
			Label(dc, value[i], px + pw - 24 - 220, y, 220, rh, 14, 600, EMBER, DT_SINGLELINE | DT_VCENTER | DT_RIGHT);
		}
		Label(dc, Dir, left, bar + 42, wide, 20, 13, 400, MIST, DT_SINGLELINE | DT_PATH_ELLIPSIS);
		Button(dc, B_MAIN, T(T_BACK), bx, by, bw, bh, 0);
		return;
	}
	if (Page == PAGE_READY || Page == PAGE_ASK) Button(dc, B_GEAR, T(T_SETTINGS), W - 40 - 120, 38, 120, 36, 0);
	if (Page == PAGE_WELCOME)
	{
		SetRect(&Hit[B_CHECK], S(left), S(bar - 44), S(left + 340), S(bar - 16));
		Fill(dc, left, bar - 40, 18, 18, Hover == B_CHECK ? BONE : MIST); Fill(dc, left + 2, bar - 38, 14, 14, INK);
		if (WantDesktop) Fill(dc, left + 5, bar - 35, 8, 8, EMBER);
		Label(dc, T(T_DESKTOP), left + 28, bar - 42, 320, 22, 14, 400, BONE, DT_SINGLELINE | DT_VCENTER);
		Label(dc, T(T_WHERE), left, bar + 16, sx - left - 16, 22, 15, 400, BONE, DT_SINGLELINE);
		SetRect(&Hit[B_WHERE], S(left - 6), S(bar + 38), S(sx - 16), S(bar + 64));
		if (Hover == B_WHERE) Fill(dc, left - 6, bar + 38, sx - 16 - left + 6, 26, SLATE);
		Label(dc, Dir, left, bar + 42, sx - left - 16 - 90, 20, 13, 400, MIST, DT_SINGLELINE | DT_PATH_ELLIPSIS);
		Label(dc, T(T_CHANGE), sx - 24 - 80, bar + 42, 80, 20, 13, 600, EMBER, DT_SINGLELINE | DT_RIGHT);
		{ const INT64 room = FreeSpace(); Size(room > 0 ? room : 0, a); _snwprintf(s, 899, T(T_FREE), a); wcscat(s, L"  ·  "); wcscat(s, T(T_NEEDS)); }
		Label(dc, s, left, bar + 70, sx - left - 16, 20, 13, 400, MIST, DT_SINGLELINE | DT_END_ELLIPSIS);
		Button(dc, B_SIDE, T(T_CANCEL), sx, by, sw, bh, 0); Button(dc, B_MAIN, T(T_INSTALL), bx, by, bw, bh, 1);
	}
	else if (Page == PAGE_WORK)
	{
		const LONGLONG done = DoneBytes, total = TotalBytes;
		Label(dc, status, left, bar + 16, wide, 22, 15, 400, BONE, DT_SINGLELINE | DT_END_ELLIPSIS);
		if (total > MAX_FILES)   // bytes, not a file count
		{
			Size(done, a); Size(total, b);
			if (Speed > 0) _snwprintf(s, 899, L"%s / %s  ·  %.1f MB/s  ·  %s", a, b, Speed / 1048576.0, detail); else _snwprintf(s, 899, L"%s / %s  ·  %s", a, b, detail);
			Label(dc, s, left, bar + 42, wide, 20, 13, 400, MIST, DT_SINGLELINE | DT_END_ELLIPSIS);
		}
		else Label(dc, detail, left, bar + 42, wide, 20, 13, 400, MIST, DT_SINGLELINE | DT_END_ELLIPSIS);
		Fill(dc, left, bar + 74, wide, 8, SLATE);
		if (total > 0) Fill(dc, left, bar + 74, (int)(wide * (double)(done > total ? total : done) / total), 8, EMBER);
		Button(dc, B_SIDE, T(T_CANCEL), bx, by, bw, bh, 0);
	}
	else if (Page == PAGE_ERROR)
	{
		Fill(dc, left, bar + 18, 4, 70, RUST);
		Label(dc, error, left + 16, bar + 16, sx - left - 32, 74, 13, 400, BONE, DT_WORDBREAK | DT_PATH_ELLIPSIS);
		Button(dc, B_SIDE, T(T_CLOSE), sx, by, sw, bh, 0); Button(dc, B_MAIN, T(T_RETRY), bx, by, bw, bh, 1);
	}
	else if (Page == PAGE_ASK)   // the big button reads Update (or Install) until the files are the published version
	{
		const int fresh = !OldVersion[0] || strcmp(OldVersion, Version), first = !Installed();
		Fill(dc, left, bar + 18, 4, 46, EMBER);
		if (first) _snwprintf(s, 899, T(T_FIRST), Version);   // nothing is here yet: no news of a new version, and no old one before an arrow
		Label(dc, first ? s : T(fresh ? T_NEW : T_REPAIR), left + 16, bar + 16, wide - 16, 24, 16, 600, BONE, DT_SINGLELINE | DT_END_ELLIPSIS);
		Size(TotalBytes, a);
		if (first) _snwprintf(s, 899, T(T_FIRST_SIZE), TotalBytes > 0 ? a : L"?");
		else _snwprintf(s, 899, T(T_NEW_SIZE), fresh ? OldVersion : Version, Version, TotalBytes > 0 ? a : L"?");
		Label(dc, s, left + 16, bar + 44, wide - 16, 20, 13, 400, MIST, DT_SINGLELINE | DT_END_ELLIPSIS);
		Button(dc, B_MAIN, T(first ? T_INSTALL : T_UPDATE), bx, by, bw, bh, 1);
	}
	else
	{
		_snwprintf(s, 899, T(T_UPTODATE), Version[0] ? Version : OldVersion);
		Label(dc, Offline ? T(T_OFFLINE) : s, left, bar + 16, wide, 22, 15, 400, BONE, DT_SINGLELINE | DT_END_ELLIPSIS);
		Label(dc, Dir, left, bar + 42, wide, 20, 13, 400, MIST, DT_SINGLELINE | DT_PATH_ELLIPSIS);
		Button(dc, B_MAIN, T(T_PLAY), bx, by, bw, bh, 1);
	}
}

static void Begin(void)
{
	Cancel = 0; DoneBytes = TotalBytes = 0; Speed = 0; Page = PAGE_WORK; Say(T(T_CONNECT), 0);
	if (SetupMode && !Install()) { Page = PAGE_ERROR; return; }
	CloseHandle(CreateThread(0, 0, Work, 0, 0, 0));
}
static void Press(int id)
{
	if (Opt)   // every row is one click: a choice steps to its next value
	{
		if (id == B_MAIN) Opt = 0;
		else if (id == B_ROW) Lang = (Lang + 1) % 3;
		else if (id == B_ROW + 1) OptScreen = (OptScreen + 1) % 3;
		else if (id == B_ROW + 2) OptKeep = !OptKeep;
		else if (id == B_ROW + 3) { WCHAR p[600]; Full(L"installed.txt", p); DeleteFileW(p); Opt = 0; Begin(); }   // nothing is trusted: every file is hashed again
		else if (id == B_ROW + 4) ShellExecuteW(0, L"open", Dir, 0, 0, SW_SHOWNORMAL);
		Options(1);
	}
	else if (id == B_GEAR) Opt = 1;
	else if (id == B_CHECK && Page == PAGE_WELCOME) WantDesktop = !WantDesktop;
	else if (id == B_WHERE) PickFolder();
	else if (id == B_MAIN && Page == PAGE_ERROR && SetupMode && !Installed()) Page = PAGE_WELCOME;   // back to where the folder can be changed
	else if (id == B_MAIN && Page == PAGE_ASK) { Agreed = 1; Begin(); }
	else if (id == B_SIDE) SendMessageW(Wnd, WM_CLOSE, 0, 0);
	else if (id == B_MAIN && (Page == PAGE_WELCOME || Page == PAGE_ERROR)) Begin();
	else if (id == B_MAIN && Page == PAGE_READY)
	{
		if (!StartGame()) Page = PAGE_ERROR;
		else if (OptKeep) ShowWindow(Wnd, SW_MINIMIZE);
		else if (Game) ShowWindow(Wnd, SW_HIDE);
		else DestroyWindow(Wnd);
	}
}

static LRESULT CALLBACK Proc(HWND w, UINT m, WPARAM wp, LPARAM lp)
{
	static LONGLONG last; static DWORD lastTick, checked;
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
		}
		if (!IsIconic(w)) InvalidateRect(w, 0, FALSE);   // the picture moves, so every tick is a frame
		return 0;
	case WM_MOUSEMOVE:
	{
		POINT p = { GET_X_LPARAM(lp), GET_Y_LPARAM(lp) }; Hover = -1;
		for (int i = 0; i < B_COUNT; ++i) if (PtInRect(&Hit[i], p)) Hover = i;
		return 0;
	}
	case WM_SETCURSOR:
		if (LOWORD(lp) == HTCLIENT) { SetCursor(LoadCursorW(0, Hover >= 0 ? IDC_HAND : IDC_ARROW)); return 1; }
		break;
	case WM_LBUTTONDOWN: case WM_LBUTTONUP:   // a click is down and up on the same button: a button released over a window that has only just come up is not one
	{
		static int down = -1; int over = -1;
		POINT p = { GET_X_LPARAM(lp), GET_Y_LPARAM(lp) };
		for (int i = 0; i < B_COUNT; ++i) if (PtInRect(&Hit[i], p)) over = i;
		if (m == WM_LBUTTONDOWN) down = over; else { if (over >= 0 && over == down) Press(over); down = -1; }
		return 0;
	}
	case WM_KEYDOWN:
		if (wp == VK_RETURN && !IsRectEmpty(&Hit[B_MAIN])) Press(B_MAIN);
		else if (wp == VK_ESCAPE) { if (Opt) Press(B_MAIN); else SendMessageW(w, WM_CLOSE, 0, 0); }
		else if (wp == VK_SPACE) Press(B_CHECK);
		return 0;
	case WM_ACTIVATE:   // left open since yesterday it would still offer yesterday's version: coming back to it after ten minutes looks again
		if (LOWORD(wp) != WA_INACTIVE && (Page == PAGE_READY || Page == PAGE_ASK) && !Opt && !SetupMode && GetTickCount() - checked > 600000) Begin();
		break;
	case WM_DONE:
		checked = GetTickCount(); Agreed = 0;
		if (Cancel || (wp == 1 && Silent)) { DestroyWindow(w); return 0; }
		Page = !wp ? PAGE_ERROR : wp == 2 ? PAGE_ASK : PAGE_READY;
		FlashWindow(w, TRUE);
		return 0;
	case WM_GAME:   // its first minutes are over, or it is
		CloseHandle(Game); Game = 0;
		if (wp)
		{
			WCHAR about[700], log[600]; Full(L"launcher.log", log); _snwprintf(about, 699, L"0x%08lX\n%s", (DWORD)wp, log); about[699] = 0;
			Fail(T_E_CLOSED, about, 0); Opt = 0; Page = PAGE_ERROR; ShowWindow(w, SW_SHOWNORMAL); FlashWindow(w, TRUE);
		}
		else if (!IsWindowVisible(w)) DestroyWindow(w);
		return 0;
	case WM_CLOSE:
		if (Page == PAGE_WORK) { Cancel = 1; Say(T(T_CANCEL), 0); return 0; }   // the worker answers with WM_DONE; parts stay for next time
		DestroyWindow(w); return 0;
	case WM_DESTROY: PostQuitMessage(0); return 0;
	}
	return DefWindowProcW(w, m, wp, lp);
}

static int Lay(const WCHAR* rel, const char* text) {WCHAR p[600]; Full(rel, p); FILE* f = _wfopen(p, L"wb"); if (!f) return 0; fputs(text, f); fclose(f); return 1;}
static int Lies(const WCHAR* rel) {WCHAR p[600]; Full(rel, p); return GetFileAttributesW(p) != INVALID_FILE_ATTRIBUTES;}
// Uninstalling takes the game's files and leaves what somebody else has put beside them; a strange folder of our name is not moved into.
static int LeavesOthers(void)
{
	WCHAR kept[MAX_PATH], top[MAX_PATH], p[600]; int ok; const int seen = NSeen;
	GetTempPathW(MAX_PATH - 60, top); wcscat(top, L"ww-selftest-dir"); wcscpy(kept, Dir);
	CreateDirectoryW(top, 0); _snwprintf(Dir, MAX_PATH - 1, L"%s\\Wildworks", top); CreateDirectoryW(Dir, 0);
	Lay(L"mine.txt", "x"); UseFolder(top); ok = wcsstr(Dir, L"\\Wildworks\\Wildworks") != 0;
	_snwprintf(Dir, MAX_PATH - 1, L"%s\\Wildworks", top); Full(L"Engine", p); CreateDirectoryW(p, 0); Full(L"Pictures", p); CreateDirectoryW(p, 0);
	ok &= Lay(L"Wildworks.exe", "x") && Lay(L"Engine\\a.dll", "x") && Lay(L"Pictures\\cat.png", "x");
	Lay(L"installed.txt", "00 1 1 Wildworks.exe\n00 1 1 Engine\\a.dll\n"); UseFolder(top); ok &= !wcsstr(Dir, L"\\Wildworks\\Wildworks");
	LoadSeen(); while (NFiles) free(Files[--NFiles].parts);
	ok &= Installed(); Halfway(1); ok &= !Installed(); Halfway(0); ok &= Installed(); Halfway(1);
	ok &= NSeen == 2 && !DropGame() && !Lies(L"Wildworks.exe") && !Lies(L"Engine") && !Lies(L"installed.txt") && Lies(L"mine.txt") && Lies(L"Pictures\\cat.png");
	Full(L"mine.txt", p); DeleteFileW(p); Full(L"Pictures\\cat.png", p); DeleteFileW(p); Full(L"Pictures", p); RemoveDirectoryW(p); RemoveDirectoryW(Dir); RemoveDirectoryW(top);
	wcscpy(Dir, kept); NSeen = seen;
	return ok;
}
static int SelfTest(void)
{
	char h[65]; WCHAR tmp[MAX_PATH]; GetTempPathW(MAX_PATH - 20, tmp); wcscat(tmp, L"ww-selftest.tmp");
	FILE* f = _wfopen(tmp, L"wb"); fputs("abc", f); fclose(f); Sha256(tmp, h); DeleteFileW(tmp);
	char good[] = "version 1.2\n" "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad x Wildworks.exe\n"
		"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad - Engine/a b.dll\n";
	char empty[] = "", cut[] = "version 1.2\n", nogame[] = "version 1.2\nba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad - a.dll\n";
	char escape[] = "version 1\nba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad x Wildworks.exe\nba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad - ../x\n";
	WCHAR kept[MAX_PATH]; wcscpy(kept, Dir);
	UseFolder(L"D:\\Games"); const int into = !wcscmp(Dir, L"D:\\Games\\Wildworks"); UseFolder(L"D:\\Games\\Wildworks\\"); const int same = !wcscmp(Dir, L"D:\\Games\\Wildworks");
	UseFolder(L"D:\\"); const int root = !wcscmp(Dir, L"D:\\Wildworks"); wcscpy(Dir, kept);
	unsigned char list[52] = "WWPARTS1", d[16]; const unsigned char sum16[16] = { 0xba, 0x78, 0x16, 0xbf, 0x8f, 0x01, 0xcf, 0xea, 0x41, 0x41, 0x40, 0xde, 0x5d, 0xae, 0x22, 0x23 };
	list[8] = 2; list[12] = 3; list[32] = 5; int n = 0; INT64 whole; Part* two = ReadParts(list, 52, &n, &whole);
	const int listed = two && n == 2 && whole == 8 && two[1].at == 3 && !ReadParts(list, 51, &n, &whole); free(two);
	Digest16("abc", 3, d);
	return !(LeavesOthers() && into && same && root && listed && !memcmp(d, sum16, 16) && FreeSpace() > 0 && !strcmp(h, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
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
	if (argc > 2 && !wcscmp(argv[1], L"--renew-test")) { wcsncpy(Dir, argv[2], MAX_PATH - 1); Renew(); return 0; }
	if (argc > 3 && !wcscmp(argv[1], L"--make-folder")) return MakeFolder(argv[2], argv[3]);
	if (argc > 2 && !wcscmp(argv[1], L"--uninstall-from")) { CoInitialize(0); return Uninstall(argv[2]); }

	const WCHAR* name = wcsrchr(Self, L'\\');
	Silent = argc > 1 && !wcscmp(argv[1], L"--install");
	SetupMode = Silent || StrStrIW(name, L"Setup") != 0;
	if (SetupMode)
	{
		if (_wgetenv(L"WW_INSTALL_DIR")) wcsncpy(Dir, _wgetenv(L"WW_INSTALL_DIR"), MAX_PATH - 1);   // for testing
		else { WCHAR p[MAX_PATH]; SHGetFolderPathW(0, CSIDL_PROGRAM_FILES, 0, 0, p); UseFolder(p); }   // never ...\Local\Wildworks: the game keeps its saves there
		WCHAR was[MAX_PATH]; DWORD n = sizeof was;   // installed before and still there: the same place again
		if (!_wgetenv(L"WW_INSTALL_DIR") && !RegGetValueW(HKEY_CURRENT_USER, UNINSTALL_KEY, L"InstallLocation", RRF_RT_REG_SZ, 0, was, &n) && was[0] && GetFileAttributesW(was) != INVALID_FILE_ATTRIBUTES) UseFolder(was);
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
	CoInitialize(0); Options(0);
	static char base[600];
	if (_wgetenv(L"WW_UPDATE_URL")) { WideCharToMultiByte(CP_UTF8, 0, _wgetenv(L"WW_UPDATE_URL"), -1, base, 600, 0, 0); Base = base; }
	Net = InternetOpenA("WildworksLauncher", INTERNET_OPEN_TYPE_PRECONFIG, 0, 0, 0);
	if (!SetupMode) { WCHAR p[600]; OpenLog(); Full(L"WildworksLauncher.old", p); DeleteFileW(p); NewName(CSIDL_PROGRAMS); NewName(CSIDL_DESKTOPDIRECTORY); }

	WNDCLASSW wc = { 0 }; wc.lpfnWndProc = Proc; wc.hInstance = inst; wc.lpszClassName = L"WildworksLauncher";
	wc.hIcon = LoadIconW(inst, MAKEINTRESOURCEW(1)); wc.hCursor = LoadCursorW(0, IDC_ARROW);
	RegisterClassW(&wc);
	const DWORD style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX;
	Wnd = CreateWindowExW(0, wc.lpszClassName, NAME, style, CW_USEDEFAULT, CW_USEDEFAULT, W, H, 0, 0, inst, 0);
	Dpi = GetDpiForWindow(Wnd);
	RECT r = { 0, 0, S(W), S(H) }, area; AdjustWindowRectExForDpi(&r, style, FALSE, 0, Dpi);
	SystemParametersInfoW(SPI_GETWORKAREA, 0, &area, 0);
	SetWindowPos(Wnd, 0, (area.left + area.right - (r.right - r.left)) / 2, (area.top + area.bottom - (r.bottom - r.top)) / 2, r.right - r.left, r.bottom - r.top, SWP_NOZORDER);
	SetTimer(Wnd, 1, 33, 0); Born = GetTickCount64();
	if (SetupMode && !Silent) Page = PAGE_WELCOME;
	else Begin();
	ShowWindow(Wnd, SW_SHOW); SetForegroundWindow(Wnd);
	MSG msg;
	while (GetMessageW(&msg, 0, 0, 0)) { TranslateMessage(&msg); DispatchMessageW(&msg); }
	return Page == PAGE_ERROR;
}
