// The Muzoo app: puts Muzoo into Home Assistant, so nobody has to copy files. One page with one button.
// One program without anything around it, so a home has nothing to build and little to fetch. make.py lays muzoo.zip, page.html, pet.webp, letters.ttf and arabic.woff2 beside it.
package main

import (
	"archive/zip"
	"bytes"
	"context"
	"crypto/tls"
	_ "embed"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"os"
	"os/signal"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"
)

//go:embed muzoo.zip
var parcel []byte

//go:embed page.html
var page []byte

//go:embed pet.webp
var pet []byte

//go:embed letters.ttf
var letters []byte

//go:embed arabic.woff2
var arabic []byte

func env(name, or string) string {
	if v, ok := os.LookupEnv(name); ok {
		return v
	}
	return or
}

const (
	name = "muzoo"
	most = 600 * time.Second // so long a restart may take
)

var (
	config     = env("MUZOO_CONFIG", "/homeassistant")
	kept       = filepath.Join(env("MUZOO_DATA", "/data"), "muzoo.json")
	supervisor = env("MUZOO_SUPERVISOR", "http://supervisor")
	pass       = env("SUPERVISOR_TOKEN", "")
	gate       = env("MUZOO_GATE", "172.30.32.2") // only Home Assistant itself may show this page
	home       = filepath.Join(config, "custom_components", name)
)

func say(a ...any) { fmt.Println(a...) }

// no is an answer that is not a yes. code 0: nobody answered.
type no struct {
	code int
	text string
}

func (n no) Error() string { return fmt.Sprintf("%d %.200s", n.code, n.text) }
func code(err error) int {
	var n no
	if errors.As(err, &n) {
		return n.code
	}
	return -1
}
func refused(err error) bool { c := code(err); return c == 401 || c == 403 }

func ask(method, path string, body, into any, wait time.Duration) error {
	var r io.Reader
	if body != nil {
		b, err := json.Marshal(body)
		if err != nil {
			return err
		}
		r = bytes.NewReader(b)
	}
	ctx, stop := context.WithTimeout(context.Background(), wait)
	defer stop()
	req, err := http.NewRequestWithContext(ctx, method, supervisor+path, r)
	if err != nil {
		return err
	}
	req.Header.Set("Authorization", "Bearer "+pass)
	req.Header.Set("Content-Type", "application/json")
	res, err := http.DefaultClient.Do(req)
	if err != nil {
		return no{0, err.Error()}
	}
	defer res.Body.Close()
	text, err := io.ReadAll(io.LimitReader(res.Body, 8<<20))
	if err != nil {
		return no{0, err.Error()}
	}
	if res.StatusCode >= 300 {
		return no{res.StatusCode, string(text)}
	}
	if into != nil && len(text) > 0 {
		if err := json.Unmarshal(text, into); err != nil {
			return no{502, string(text)}
		}
	}
	return nil
}

const soon = 30 * time.Second

func version(folder string) string {
	b, err := os.ReadFile(filepath.Join(folder, "manifest.json"))
	var m struct{ Version string }
	if err != nil || json.Unmarshal(b, &m) != nil {
		return ""
	}
	return m.Version
}

// atLeast tells whether version a is b or newer.
func atLeast(a, b string) bool {
	x, y := strings.Split(a, "."), strings.Split(b, ".")
	for i := 0; i < len(x) || i < len(y); i++ {
		var m, n int
		if i < len(x) {
			m, _ = strconv.Atoi(x[i])
		}
		if i < len(y) {
			n, _ = strconv.Atoi(y[i])
		}
		if m != n {
			return m > n
		}
	}
	return true
}

// mover knows how far the moving in is.
type mover struct {
	sync.Mutex // held while it looks; seen guards what the page reads meanwhile
	seen       sync.Mutex
	state, why string
	since      time.Time
	new        string
	done       bool // it was added once. Whoever takes it away later means it
	told       string
	busy       bool      // the restart was asked for and is not over
	was        bool      // it has restarted since the files are here
	next       time.Time // when to try to add it again
}

func newMover() (*mover, error) {
	m := &mover{state: "copy", since: time.Now()}
	z, err := zip.NewReader(bytes.NewReader(parcel), int64(len(parcel)))
	if err != nil {
		return nil, err
	}
	f, err := z.Open("manifest.json")
	if err != nil {
		return nil, err
	}
	defer f.Close()
	var info struct{ Version string }
	if err := json.NewDecoder(f).Decode(&info); err != nil {
		return nil, err
	}
	m.new = info.Version
	var k struct{ Done bool }
	if b, err := os.ReadFile(kept); err == nil && json.Unmarshal(b, &k) == nil {
		m.done = k.Done
	}
	return m, nil
}

func (m *mover) keep() {
	m.done = true
	if err := os.WriteFile(kept, []byte(`{"done": true}`), 0o644); err != nil {
		say("Could not remember it:", err)
	}
}

func (m *mover) to(state, why string) {
	m.seen.Lock()
	defer m.seen.Unlock()
	if state != m.state {
		say("Now:", state, why)
		m.since = time.Now()
	}
	m.state, m.why = state, why
}

// ---- the files

// files puts them in their place, all at once or not at all. A newer version, for example from the Marketplace, stays.
func (m *mover) files() error {
	if have := version(home); have != "" && atLeast(have, m.new) {
		return nil
	}
	in := filepath.Dir(home)
	if err := os.MkdirAll(in, 0o755); err != nil {
		return err
	}
	fresh, old := filepath.Join(in, "."+name+"-new"), filepath.Join(in, "."+name+"-old")
	os.RemoveAll(fresh)
	os.RemoveAll(old)
	if err := unpack(fresh); err != nil {
		return err
	}
	if version(fresh) != m.new {
		return errors.New("the copy is not complete")
	}
	had := os.Rename(home, old) == nil
	if err := os.Rename(fresh, home); err != nil {
		if had {
			os.Rename(old, home)
		}
		return err
	}
	os.RemoveAll(old)
	say("Put version", m.new, "in its place")
	return nil
}

func unpack(to string) error {
	z, err := zip.NewReader(bytes.NewReader(parcel), int64(len(parcel)))
	if err != nil {
		return err
	}
	for _, f := range z.File {
		if !filepath.IsLocal(f.Name) {
			return errors.New("a strange name: " + f.Name)
		}
		p := filepath.Join(to, f.Name)
		if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
			return err
		}
		r, err := f.Open()
		if err != nil {
			return err
		}
		b, err := io.ReadAll(r)
		r.Close()
		if err != nil {
			return err
		}
		if err := os.WriteFile(p, b, 0o644); err != nil {
			return err
		}
	}
	return nil
}

// ---- Home Assistant

type entry struct {
	ID string `json:"entry_id"`
}

func entries() (l []entry, err error) {
	return l, ask("GET", "/core/api/config/config_entries/entry?domain="+name, nil, &l, soon)
}

// It is the same machine, by another name, so its certificate cannot fit.
var near = http.Client{Timeout: 10 * time.Second, Transport: &http.Transport{TLSClientConfig: &tls.Config{InsecureSkipVerify: true}}, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}

// runs tells whether Home Assistant runs the version that lies there. Each version has pages at its own address.
func runs() (bool, error) {
	at := env("MUZOO_CORE", "")
	if at == "" {
		var info struct {
			Data struct {
				Port int
				SSL  bool
			}
		}
		if err := ask("GET", "/core/info", nil, &info, soon); err != nil {
			return false, err
		}
		if info.Data.Port == 0 {
			info.Data.Port = 8123
		}
		at = fmt.Sprintf("http://homeassistant:%d", info.Data.Port)
		if info.Data.SSL {
			at = "https" + at[4:]
		}
	}
	r, err := near.Get(at + "/" + name + "_files/" + version(home) + "/setup.html")
	if err != nil {
		return false, no{0, err.Error()}
	}
	r.Body.Close()
	return r.StatusCode == 200, nil
}

// add adds Muzoo, as somebody would under Devices & services. Gives the next state.
func add() (string, error) {
	var flow struct {
		Type, Reason string
		ID           string `json:"flow_id"`
	}
	err := ask("POST", "/core/api/config/config_entries/flow", map[string]any{"handler": name}, &flow, soon)
	if err == nil && flow.Type == "form" {
		err = ask("POST", "/core/api/config/config_entries/flow/"+flow.ID, map[string]any{}, &flow, soon)
	}
	switch {
	case code(err) == 404:
		return "restart", nil // it does not know Muzoo yet
	case refused(err):
		return "add", nil // then one press by hand
	case err != nil:
		return "", err
	case flow.Type == "create_entry" || flow.Reason == "single_instance_allowed":
		return "ready", nil
	}
	return "add", nil
}

// look sees how far it is, and does the next thing that needs nobody.
func (m *mover) look() {
	m.Lock()
	defer m.Unlock()
	if m.state == "gone" || m.state == "copy" && !m.copied() {
		return
	}
	if m.state == "restarting" && m.busy && time.Since(m.since) < most {
		return
	}
	now, err := m.find()
	switch {
	case refused(err): // this app may not look. Then one press by hand
		now = "restart"
		if m.was {
			now = "add"
		}
		say("Home Assistant does not let this app in:", err)
	case err != nil:
		if m.state == "restarting" && time.Since(m.since) < most {
			return
		}
		say("Home Assistant does not answer:", err)
		m.to("wait", "")
		return
	}
	if now == "" || now == "restart" && m.state == "trouble" {
		return
	}
	m.to(now, "")
	m.tell()
}

func (m *mover) find() (string, error) {
	l, err := entries()
	switch {
	case err != nil:
		return "", err
	case len(l) > 0:
		if !m.done {
			m.keep()
		}
		if ok, err := runs(); ok || err != nil {
			return "ready", err
		}
		return "restart", nil
	case m.done:
		return "away", nil
	case (m.state == "restart" || m.state == "trouble") && time.Now().Before(m.next):
		return "", nil // it cannot know Muzoo before a restart, and says so in its log every time
	}
	m.next = time.Now().Add(most)
	now, err := add()
	if now == "ready" {
		m.keep()
	}
	return now, err
}

func (m *mover) copied() bool {
	if err := m.files(); err != nil {
		say("Could not put the files in place:", err)
		m.to("copy", "files")
		return false
	}
	return true
}

// tell leaves a note in Home Assistant while somebody has to press something.
func (m *mover) tell() {
	want := ""
	if m.state == "restart" || m.state == "add" {
		want = m.state
	}
	if want == m.told {
		return
	}
	var err error
	if want == "" {
		err = ask("POST", "/core/api/services/persistent_notification/dismiss", map[string]any{"notification_id": "muzoo_app"}, nil, soon)
	} else {
		var self struct{ Data struct{ Slug string } }
		if err = ask("GET", "/addons/self/info", nil, &self, soon); err == nil {
			words := "Muzoo is nearly there. [Open the Muzoo app](/app/" + self.Data.Slug + ") and press the button."
			if want == "restart" {
				words = "Muzoo is nearly there. Home Assistant needs one restart to finish, and it waits until you say so. [Choose when](/app/" + self.Data.Slug + ")"
			}
			err = ask("POST", "/core/api/services/persistent_notification/create", map[string]any{"notification_id": "muzoo_app", "title": "Muzoo",
				"message": words}, nil, soon)
		}
	}
	if err != nil {
		say("No note:", err)
		return
	}
	m.told = want
}

// ---- the buttons

// finish restarts Home Assistant, after it has looked over its own settings.
func (m *mover) finish() error {
	m.Lock()
	if m.state != "restart" && m.state != "trouble" {
		m.Unlock()
		return nil
	}
	m.busy = true
	m.to("restarting", "")
	m.Unlock()
	stop := func(why string) { m.Lock(); m.busy = false; m.to("trouble", why); m.Unlock() }
	if err := ask("POST", "/core/check", nil, nil, 300*time.Second); err != nil {
		say("Looking over the settings:", err)
		if refused(err) {
			stop("pass")
			return nil
		} else if code(err) > 0 {
			stop("check")
			return nil
		}
	}
	err := ask("POST", "/core/restart", nil, nil, most)
	if refused(err) {
		say("May not restart it:", err)
		stop("pass")
		return nil
	} else if err != nil {
		say("While restarting:", err) // the look afterwards decides
	}
	m.Lock()
	m.busy, m.was = false, true
	m.Unlock()
	return nil
}

// again brings it back after somebody took it away.
func (m *mover) again() error {
	m.Lock()
	os.Remove(kept)
	m.done, m.next = false, time.Time{}
	m.to("copy", "")
	m.Unlock()
	m.look()
	return nil
}

func (m *mover) remove() error {
	m.Lock()
	defer m.Unlock()
	l, err := entries()
	if err != nil {
		return err
	}
	for _, e := range l {
		if err := ask("DELETE", "/core/api/config/config_entries/entry/"+e.ID, nil, nil, soon); err != nil {
			return err
		}
	}
	if err := os.RemoveAll(home); err != nil {
		return err
	}
	m.to("gone", "")
	m.tell()
	return nil
}

// ServeHTTP shows the page. Reached only through Home Assistant, where only an administrator can open it.
func (m *mover) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	h := w.Header()
	h.Set("Cache-Control", "no-store")
	if from, _, _ := net.SplitHostPort(r.RemoteAddr); gate != "" && from != gate {
		w.WriteHeader(403)
		return
	}
	what := strings.Trim(r.URL.Path, "/")
	if r.Method == "POST" {
		do := map[string]func() error{"finish": m.finish, "again": m.again, "remove": m.remove}[what]
		if do == nil || r.Header.Get("X-Muzoo") != "1" { // another page cannot send this
			w.WriteHeader(404)
			return
		}
		go func() {
			if err := do(); err != nil {
				say("That did not work:", err)
			}
		}()
		h.Set("Content-Type", "application/json")
		io.WriteString(w, "{}")
		return
	}
	switch what {
	case "":
		h.Set("Content-Type", "text/html; charset=utf-8")
		w.Write(page)
	case "pet.webp":
		h.Set("Content-Type", "image/webp")
		w.Write(pet)
	case "letters.ttf":
		h.Set("Content-Type", "font/ttf")
		w.Write(letters)
	case "arabic.woff2":
		h.Set("Content-Type", "font/woff2")
		w.Write(arabic)
	case "state":
		h.Set("Content-Type", "application/json")
		m.seen.Lock()
		about := map[string]any{"state": m.state, "why": m.why, "version": m.new, "for": int(time.Since(m.since).Seconds())}
		m.seen.Unlock()
		json.NewEncoder(w).Encode(about)
	default:
		w.WriteHeader(404)
	}
}

func main() {
	m, err := newMover()
	if err != nil {
		say("This copy of the app is broken:", err)
		os.Exit(1)
	}
	if pass == "" {
		say("Home Assistant gave this app no pass, so it cannot ask anything")
	}
	go func() {
		say(http.ListenAndServe(":"+env("MUZOO_PORT", "8099"), m))
		os.Exit(1)
	}()
	end := make(chan os.Signal, 1)
	signal.Notify(end, syscall.SIGTERM, syscall.SIGINT)
	for {
		m.look()
		wait := 5 * time.Second
		m.seen.Lock()
		if m.state == "ready" || m.state == "away" || m.state == "gone" {
			wait = 600 * time.Second
		}
		m.seen.Unlock()
		select {
		case <-end:
			return
		case <-time.After(wait):
		}
	}
}
