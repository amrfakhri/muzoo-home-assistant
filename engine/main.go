// Zuzu in a browser: the movements and pictures of the screen version, drawn by the graphics chip.
package main

import (
	"encoding/json"
	"fmt"
	"maps"
	"math"
	"runtime/debug"
	"slices"
	"sort"
	"strings"
	"syscall/js"
	"time"
	"unsafe"
)

const (
	atlasW = 4096
	sheet  = 2 // one more whenever something in the large picture gets another place: then the last dist/core.webp goes to sheets/coreN.webp, SHEET in stage.js counts too, and ha.sh takes it along
	border = 8
	words  = 24 // numbers for one picture on the screen
	most   = 700
	petW   = 1536 // this corner of the large picture belongs to the pet that was chosen
	petH   = 776
	suitW  = 1024 // and the place beside it to the clothes of a season
	finer  = .8   // these are drawn at 1.25
)

var (
	fit   = [4]float64{0, 0, 1, 0} // how a hat sits on this pet: aside, up, size, turn
	roomy = true                   // there is room beside the pet
)

// festive fades the bow tie while something is wrong.
func festive(s *show, t, out float64) float64 {
	if s.sc.sad || s.sc.name == "pray" {
		return math.Min(1, 1-ease(t/.5)+out)
	}
	return 1
}

// hat puts the hat of a season on a head that moves: hx, hy is where the head turns now, from is where it does at rest.
func (s *show) hat(t, out float64, w warp, hx, hy float64, from [2]float64, lean float64) {
	a := s.a
	g := a.cap
	if g == nil {
		return
	}
	al := 1.0
	if s.sc.sad || s.sc.name == "pray" {
		al = math.Min(1, 1-ease(t/.5)+out)
	}
	p := a.at["cap"]
	x, y := ((p[0]+p[2])/2-from[0])*fit[2]+fit[0], p[3]+fit[1]-from[1] // a smaller head: a flower at the side comes closer too
	c, n := math.Cos(lean), math.Sin(lean)
	s.c.part(g, place{float64(g.w) / 2, float64(g.h), hx + x*c - y*n - a.Floor[0], hy + x*n + y*c - a.Floor[1], finer * fit[2], finer * fit[2], fit[3] + lean, al}, w)
}

type slot struct {
	x, y int
	left bool   // belongs to the words, which go above Zuzu on a tall screen
	prop string // the alert whose own thing this is: a picture of its own, loaded when it is needed
}

type stage struct {
	a     *assets
	c     *canvas
	s     *show
	at    map[*sprite]slot
	atlas []byte
	high  int                  // how tall the large picture is
	props map[string][]*sprite // each alert's own thing
	calm  bool                 // less movement
	plain bool                 // the page writes the words: another language
	face  string               // how the clock is written
	mouth map[string][]float64
	size  map[string]float64 // how long each sound is
	first map[string]voice   // the first language, to come back to
	out   [words * most]float32
	head  [16]float32
	start float64 // when the scene began, seconds
	have  string  // the alert whose thing is loaded
	said  float64
	tint  [3]float64
	glow  float64
	clock float64
	down  bool
	brow  *sprite // of the first pet
	fx    float64
	fy    float64
	last  float64
}

type voice struct {
	Size  float64
	Mouth []float64
}

// speak takes over the voice of another language, or the first one again.
func (g *stage) speak(text string) {
	in := map[string]voice{}
	if text != "" && json.Unmarshal([]byte(text), &in) != nil {
		return
	}
	for n, v := range g.first {
		if o, ok := in[n]; ok {
			v = o
		}
		g.size[n], g.mouth[n] = v.Size, v.Mouth
	}
	for n := range g.mouth { // what it says when it is touched is not in the pet itself, only in the voice of a language
		if _, ok := g.first[n]; !ok {
			delete(g.mouth, n)
			delete(g.size, n)
		}
	}
	for n, v := range in {
		if _, ok := g.first[n]; !ok && len(v.Mouth) > 0 {
			g.size[n], g.mouth[n] = v.Size, v.Mouth
		}
	}
}

// tell says something in the middle of a scene, or while nothing else happens.
func (g *stage) tell(n string, now float64) {
	g.say(n, now)
	if m := g.mouth[n]; m != nil {
		g.a.mouth = append(make([]float64, int(max(0, g.s.t)*100)), m...)
	}
}

// more says the same once more while a hand goes on, and the mouth moves with it.
func (g *stage) more(n string, now float64) {
	g.say(n, now)
	if m := g.mouth[n]; m != nil && g.a.mouth != nil {
		all := make([]float64, int(max(0, g.s.t)*100), int(max(0, g.s.t)*100)+len(m))
		copy(all, g.a.mouth)
		g.a.mouth = append(all, m...)
	}
}

// idle is Zuzu at home with nothing to do: it breathes, looks about, and now and then has a little bounce.
func idle(s *show, p *pose, t, b float64) {
	if alone(s, p, t) { // busy with a habit of its own
		return
	}
	look := func(from, to, way, up float64) {
		u := math.Mod(t, 14)
		e := ease((u-from)/.35) * (1 - ease((u-to)/.4))
		p.ex += way * e
		p.ey += up * e
		p.yaw += .55 * way * e
		p.rz += .035 * way * e
		p.x += 9 * way * e
	}
	look(2.2, 3.7, -.9, -.25)
	look(5.4, 6.8, .85, .1)
	look(10.6, 12.2, -.5, -.6)
}

func init() {
	for _, n := range others {
		sc := n
		sc.split, sc.length = true, sc.leave+1.1
		scenes[sc.name] = &sc
	}
	scenes["idle"] = &scene{name: "idle", mild: true, settle: 1e9, leave: 1e9, length: 1e9, act: idle}
}

// put finds a place for every picture in one large one.
func (g *stage) put(list []*sprite, left map[*sprite]bool) {
	sort.SliceStable(list, func(i, j int) bool { return list[i].h > list[j].h })
	pet := map[*sprite]bool{}
	for _, s := range g.a.pic {
		pet[s] = true
	}
	lay := func(mine bool, to int, first func(y int) int) (int, int) {
		y, row := border, 0
		x := first(y)
		for _, s := range list {
			if _, ok := g.at[s]; ok || pet[s] != mine {
				continue
			}
			if x+s.w+border > to {
				y, row = y+row+border, 0
				x = first(y)
			}
			row = max(row, s.h)
			g.at[s] = slot{x, y, left[s], ""}
			x += s.w + border
		}
		return y, row
	}
	if y, row := lay(true, petW, func(int) int { return border }); y+row > petH {
		panic("the pet does not fit")
	}
	y, row := lay(false, atlasW, func(y int) int { // beside the pet, then below it
		if y < petH {
			return petW + suitW + border
		}
		return border
	})
	g.high = (y + row + border + 255) / 256 * 256
	if g.high > 4096 {
		panic("the pictures do not fit")
	}
	g.atlas = make([]byte, atlasW*g.high*4)
	for s, at := range g.at {
		if at.prop != "" {
			continue
		}
		x, y := at.x, at.y
		for j := 0; j < s.h; j++ {
			for i := 0; i < s.w; i++ {
				v, k := s.pix[j*s.w+i], ((y+j)*atlasW+x+i)*4
				g.atlas[k], g.atlas[k+1], g.atlas[k+2], g.atlas[k+3] = byte(v>>16), byte(v>>8), byte(v), byte(v>>24)
			}
		}
	}
}

var treat *sprite // what the pet hides in its hand

// heart is a heart with soft edges, and a shine on a larger one.
func heart(w, h int) *sprite {
	const fine = 6
	s := &sprite{w, h, make([]uint32, w*h)}
	for y := 1; y < h-1; y++ {
		for x := 1; x < w-1; x++ {
			in := 0
			for i := 0; i < fine*fine; i++ {
				u := ((float64(x)+(float64(i%fine)+.5)/fine)/float64(w)*2 - 1) * 1.24
				v := .12 - ((float64(y)+(float64(i/fine)+.5)/fine)/float64(h)*2-1)*1.2
				if k := u*u + v*v - 1; k*k*k-u*u*v*v*v < 0 {
					in++
				}
			}
			c := uint32(0xffff5f6d)
			if w > 100 {
				u, v := float64(x)/float64(w), float64(y)/float64(h)
				k := math.Exp(-(math.Pow((u-.29)/.12, 2) + math.Pow((v-.27)/.1, 2)))
				d := 1 - .22*v
				part := func(b float64) uint32 { return uint32(b*d + (255-b*d)*.7*k) }
				c = 0xff000000 | part(255)<<16 | part(95)<<8 | part(109)
			}
			s.pix[y*w+x] = scale(c, uint32(in*255/(fine*fine)))
		}
	}
	return s
}

func bytesOf(b []byte) js.Value {
	u := js.Global().Get("Uint8Array").New(len(b))
	js.CopyBytesToJS(u, b)
	return u
}

func floats(f []float32) []byte { return unsafe.Slice((*byte)(unsafe.Pointer(&f[0])), len(f)*4) }

// names lists every picture that is always there.
func names(a *assets) map[string]*sprite {
	out := map[string]*sprite{"shade": a.shade, "star": a.star, "brow": a.brow, "heart": a.heart, "drop": a.drop, "cloud": a.cloud, "note": noteS, "treat": treat, "mat": matS, "flake": a.flake}
	for n, s := range a.pic {
		out["pic:"+n] = s
	}
	for n, s := range airS {
		out["air:"+n] = s
	}
	for r, s := range a.digit {
		out["digit:"+string(r)] = s
	}
	for n, f := range a.fonts {
		for r, s := range f.glyph {
			out["glyph:"+n+":"+string(r)] = s
		}
	}
	return out
}

// baked is what bake.js wrote down: where each picture is in the large one, so that nothing has to be unpacked here.
type baked struct {
	High, RoomW, RoomH int
	At                 map[string][5]int // width, height, place, belongs to the words
	Props              map[string][][4]int
	Size               map[string]float64
}

func (g *stage) bake(roomW, roomH int) string {
	out := baked{g.high, roomW, roomH, map[string][5]int{}, map[string][][4]int{}, g.size}
	for n, s := range names(g.a) {
		at, l := g.at[s], 0
		if at.left {
			l = 1
		}
		out.At[n] = [5]int{s.w, s.h, at.x, at.y, l}
	}
	for n, p := range g.props {
		for _, s := range p {
			out.Props[n] = append(out.Props[n], [4]int{s.w, s.h, g.at[s].x, g.at[s].y})
		}
	}
	b, _ := json.Marshal(out)
	return string(b)
}

func bakedStage(text []byte) *stage {
	var in baked
	if json.Unmarshal(text, &in) != nil {
		panic("baked.json")
	}
	a := &assets{pic: map[string]*sprite{}, digit: map[rune]*sprite{}, fonts: map[string]*font{}, keep: true}
	b, _ := art.ReadFile("art/parts.json")
	if err := json.Unmarshal(b, &a.info); err != nil {
		panic(err)
	}
	for n, f := range a.info.Fonts {
		a.fonts[n] = &font{f, map[rune]*sprite{}}
	}
	g := &stage{a: a, c: &canvas{}, at: map[*sprite]slot{}, mouth: map[string][]float64{}, size: in.Size, props: map[string][]*sprite{}, face: "3:04", first: map[string]voice{}, high: in.High}
	for n, v := range in.At {
		s := &sprite{w: v[0], h: v[1]}
		g.at[s] = slot{v[2], v[3], v[4] == 1, ""}
		part := strings.SplitN(n, ":", 2)
		switch part[0] {
		case "shade":
			a.shade = s
		case "star":
			a.star = s
		case "brow":
			a.brow = s
		case "heart":
			a.heart = s
		case "drop":
			a.drop = s
		case "cloud":
			a.cloud = s
		case "treat":
			treat = s
		case "mat":
			matS = s
		case "flake":
			a.flake = s
		case "note":
			noteS = s
		case "pic":
			a.pic[part[1]] = s
		case "air":
			airS[part[1]] = s
		case "digit":
			a.digit[[]rune(part[1])[0]] = s
		case "glyph":
			f, r, _ := strings.Cut(part[1], ":")
			a.fonts[f].glyph[[]rune(r)[0]] = s
		}
	}
	if f := a.fonts["big"]; f != nil && f.glyph['z'] != nil { // its breath stays with the pet, not with the words
		z := f.glyph['z']
		at := g.at[z]
		zzz = &sprite{w: z.w, h: z.h}
		g.at[zzz] = slot{at.x, at.y, false, ""}
	}
	a.coin = []*sprite{treat}
	a.Coin.N = 1
	for n, l := range in.Props {
		for _, v := range l {
			s := &sprite{w: v[0], h: v[1]}
			g.at[s] = slot{v[2], v[3], true, n}
			g.props[n] = append(g.props[n], s)
		}
	}
	for n := range in.Size {
		b, _ := art.ReadFile("art/" + n + ".json")
		var m []float64
		json.Unmarshal(b, &m)
		g.mouth[n], g.first[n] = m, voice{in.Size[n], m}
	}
	g.s = newShow(a, g.c, scenes["idle"], "", "", time.Now(), time.Now().UnixNano())
	g.s.went = true
	var own []any
	for n := range in.Props {
		own = append(own, n)
	}
	debug.SetGCPercent(400)
	js.Global().Get("zuzuHost").Call("assets", map[string]any{"sheet": sheet, "props": own, "w": atlasW, "h": g.high, "roomW": in.RoomW, "roomH": in.RoomH, "feetX": g.s.in[0], "feetY": g.s.in[1]})
	return g
}

func newStage() *stage {
	if b, _ := art.ReadFile("art/baked.json"); len(b) > 0 {
		return bakedStage(b)
	}
	baking := js.Global().Get("zuzuHost").Get("baking").Truthy()
	things := map[string]any{}
	g := &stage{a: loadAssets(), at: map[*sprite]slot{}, mouth: map[string][]float64{}, size: map[string]float64{}, props: map[string][]*sprite{}, face: "3:04"}
	a := g.a
	sound := map[string]any{}
	files, _ := art.ReadDir("art")
	for _, f := range files {
		n, ok := strings.CutSuffix(f.Name(), ".snd")
		if !ok {
			continue
		}
		a.now = ""
		a.keep = true // no room of its own: the graphics chip colours it
		a.ready(n)
		g.props[n] = a.prop
		g.mouth[n] = a.mouth
		g.size[n] = float64(len(a.sound)) / 48000
		sound[n] = bytesOf(a.sound)
	}
	for _, sc := range others { // these have no voice of their own yet, only a picture
		sheet := load("p_" + sc.name)
		for i := 0; i < sheet.w/sheet.h; i++ {
			g.props[sc.name] = append(g.props[sc.name], sheet.cut(i*sheet.h, 0, sheet.h, sheet.h))
		}
	}
	g.first = map[string]voice{}
	for n := range g.size {
		g.first[n] = voice{g.size[n], g.mouth[n]}
	}
	a.heart, noteS, treat, matS = heart(64, 60), note(), heart(176, 165), load("mat")
	left := map[*sprite]bool{}
	var list []*sprite
	add := func(s *sprite, l bool) { list = append(list, s); left[s] = l }
	for _, k := range slices.Sorted(maps.Keys(a.pic)) { // always the same order, so every build gives the same large picture
		add(a.pic[k], false)
	}
	for _, s := range []*sprite{a.shade, a.star, a.brow, a.heart, a.drop, noteS, treat, matS, a.flake} {
		add(s, false)
	}
	for _, k := range slices.Sorted(maps.Keys(a.digit)) {
		add(a.digit[k], true)
	}
	for _, n := range slices.Sorted(maps.Keys(a.fonts)) {
		f := a.fonts[n]
		for _, k := range slices.Sorted(maps.Keys(f.glyph)) {
			add(f.glyph[k], true)
		}
	}
	addAir(add)
	add(a.cloud, true)
	for n, p := range g.props {
		if !baking {
			for _, s := range p {
				add(s, true)
			}
		} else if len(p) > 0 { // each on a sheet of its own, eight in a row
			w, h := 8*(p[0].w+border)+border, (len(p)+7)/8*(p[0].h+border)+border
			out := make([]byte, w*h*4)
			for i, s := range p {
				at := slot{border + i%8*(s.w+border), border + i/8*(s.h+border), true, n}
				g.at[s] = at
				for j, v := range s.pix {
					k := ((at.y+j/s.w)*w + at.x + j%s.w) * 4
					out[k], out[k+1], out[k+2], out[k+3] = byte(v>>16), byte(v>>8), byte(v), byte(v>>24)
				}
			}
			things[n] = map[string]any{"w": w, "h": h, "pix": bytesOf(out)}
		}
	}
	g.put(list, left)
	back := load("bg")
	rb := make([]byte, back.w*back.h*4)
	for i, v := range back.pix {
		rb[i*4], rb[i*4+1], rb[i*4+2], rb[i*4+3] = byte(v>>16), byte(v>>8), byte(v), 255
	}
	g.c = &canvas{}
	a.prop, a.mouth, a.sound = nil, nil, nil
	g.s = newShow(a, g.c, scenes["idle"], "", "", time.Now(), time.Now().UnixNano())
	g.s.went = true
	if baking {
		js.Global().Get("zuzuHost").Call("baked", g.bake(back.w, back.h), things)
	}
	js.Global().Get("zuzuHost").Call("assets", map[string]any{
		"sheet": sheet,
		"atlas": bytesOf(g.atlas), "w": atlasW, "h": g.high,
		"room": bytesOf(rb), "roomW": back.w, "roomH": back.h,
		"sound": sound, "feetX": g.s.in[0], "feetY": g.s.in[1],
	})
	g.atlas = nil
	for _, s := range list { // the graphics chip has them now
		s.pix = nil
	}
	a.bg, a.mood, a.mixed, a.coin = nil, nil, nil, a.coin[:1]
	debug.SetGCPercent(400)
	debug.FreeOSMemory()
	return g
}

func (g *stage) say(n string, now float64) {
	g.said = now
	js.Global().Get("zuzuHost").Call("say", n)
}

// play starts a scene, with other words if there are any. bare leaves out its picture and its voice.
func (g *stage) play(n string, now float64, say ...string) {
	to := scenes[n]
	if to == nil {
		return
	}
	sc := *to
	if n == "door" {
		sc.sub = "Front door"
	}
	bare := false
	voice := n // whose words are heard: of the scene itself, or others that fit better
	if len(say) > 2 {
		if say[0] != "" {
			sc.head = say[0]
		}
		sc.sub, bare = say[1], say[2] != ""
		if len(say) > 3 && say[3] != "" {
			voice = say[3]
		}
	}
	if n == "idle" && g.calm {
		sc.act = func(s *show, p *pose, t, b float64) {}
	}
	a := g.a
	a.now, a.mouth, a.prop = n, g.mouth[voice], g.props[n]
	if bare {
		a.prop = nil
		if voice == n {
			a.mouth = nil
		}
	}
	if sc.tint != [3]float64{} {
		g.tint = sc.tint
	}
	g.s.next(&sc)
	g.start = now
	if (voice != n || !bare) && n != "idle" { // without a voice for it, the page has a melody
		g.say(voice, now)
	} else {
		js.Global().Get("zuzuHost").Call("say", "")
	}
}

func (g *stage) touch(kind string, x, y, now float64) {
	s := g.s
	switch kind {
	case "down":
		g.down, g.fx, g.fy = true, x, y
		g.lay(x, y)
		if s.on(x, y) && s.sc.name == "idle" {
			if g.plain {
				g.play("hug", now, " ", "", "")
			} else {
				g.play("hug", now)
			}
			g.s.q.v -= 3.5
		} else if s.sc.name == "purr" || s.sc.name == "tickle" { // one stroke after the other
		} else {
			s.tap(x, y)
		}
		s.feel(x, y)
	case "move":
		g.fx, g.fy = x, y
		if g.down {
			g.stroke(x, y, now)
		} else { // the eyes follow a mouse
			s.feel(x, y)
		}
	case "up":
		g.down = false
	}
}

// frame brings Zuzu to this moment and writes down what to draw. lag is how far the speaker is behind.
func (g *stage) frame(now, lag float64) int {
	s := g.s
	if g.last == 0 {
		g.start, g.last = now, now
	}
	dt := math.Min(.1, now-g.last)
	g.last = now
	if s.sc.name == "idle" {
		lag = 0
	}
	to := now - g.start - lag
	if to-s.t > .25 { // held up: carry on from here rather than jump
		g.start += to - s.t - .03
		to = s.t + .03
	}
	for s.t < to-1e-9 {
		d := math.Min(1./240, to-s.t)
		s.step(d)
		follow(s, g.calm, d)
	}
	if g.down {
		s.feel(g.fx, g.fy)
		if s.sc.stay && s.on(g.fx, g.fy) && s.t < s.sc.leave {
			if d := s.t + .7 - s.sc.settle; d > 0 {
				s.sc.settle, s.sc.leave, s.sc.length = s.sc.settle+d, s.sc.leave+d, s.sc.length+d
			}
			if now-g.said > g.size[s.sc.name]+.4 {
				g.more(s.sc.name, now)
			}
		}
	}
	if s.t >= s.sc.length {
		g.play("idle", now)
	}
	want := 0.0
	if s.sc.tint != [3]float64{} && s.t < s.sc.leave {
		want = 1
	}
	step := dt / .6
	g.glow += math.Max(-step, math.Min(step, want-g.glow))
	if g.calm {
		s.bits = nil
	}
	s.draw()
	home := 0.0
	if s.sc.name == "idle" {
		g.clock = math.Min(1, g.clock+dt/.45)
		home = 1
		s.clock = time.Now().Format(g.face)
	} else if g.clock > 0 {
		g.clock = math.Max(0, g.clock-dt/.3)
		home = 1
	}
	if o := ease(g.clock); home*o > 0 {
		x := 77.0
		for _, d := range s.clock {
			p := g.a.digit[d]
			g.c.part(p, place{0, 0, x, 200 - 18*(1-o), 1, 1, 0, o}, warp{zoom: 1, sx: 1, sy: 1})
			x += float64(p.w) - 6
		}
	}
	if s.sc.name != "idle" && s.t > s.sc.leave+.8 {
		g.clock = 1 // the scene has brought it back
	}
	n := 0
	for i := range g.c.cmds {
		k := &g.c.cmds[i]
		if n == most {
			break
		}
		o := g.out[n*words : (n+1)*words]
		o[0], o[1], o[2], o[3] = float32(k.x0), float32(k.y0), float32(k.x1), float32(k.y1)
		o[20], o[21], o[22], o[23] = float32(k.a)/255, 0, 1, 0
		if k.s == nil {
			o[4], o[5], o[6], o[7], o[8], o[9] = k.cx, k.cy, k.c, k.sn, k.hw, k.hh
			o[10], o[11], o[12] = float32(k.color>>16&255)/255, float32(k.color>>8&255)/255, float32(k.color&255)/255
			o[21] = 1
		} else {
			at, ok := g.at[k.s]
			if !ok || at.prop != "" && at.prop != g.have {
				continue
			}
			if at.prop != "" {
				o[23] = 1
			}
			for j, q := range [2]quad{k.u, k.v} {
				o[4+j*6], o[5+j*6], o[6+j*6], o[7+j*6], o[8+j*6], o[9+j*6] = float32(q.k), float32(q.x), float32(q.y), float32(q.xx), float32(q.xy), float32(q.yy)
			}
			o[16], o[17], o[18], o[19] = float32(at.x), float32(at.y), float32(k.s.w), float32(k.s.h)
			if at.left {
				o[22] = 0
			}
		}
		n++
	}
	g.c.cmds = g.c.cmds[:0]
	begin := .75 // when the words come
	if s.sc.tap {
		begin = .12
	}
	g.head = [16]float32{float32(n), float32(ease(g.glow)), float32(g.tint[0]), float32(g.tint[1]), float32(g.tint[2]), float32(s.t), float32(s.sc.leave), float32(begin)}
	return n
}

var whole map[string]bool // the parts that every character has

// own are parts that only some have
var own = map[string]bool{"fore0": true, "fore1": true, "mug": true, "glow": true, "alarm0": true, "alarm1": true, "ear0": true, "ear1": true, "tail": true, "tip": true, "top": true, "leaf": true, "lamp": true,
	"neck": true, "beak": true, "tuft0": true, "tuft1": true, "wide0": true, "wide1": true, "pup0": true, "pup1": true, "shut0": true, "shut1": true,
	"fl0": true, "fl1": true, "fl2": true, "base0": true, "base1": true, "mad0": true, "mad1": true, "shades": true, "phones": true, "orb": true, "fur0": true, "fur1": true, "quest": true, "spark": true, "ember": true, "ring": true,
	"f_door": true, "f_drop": true, "f_flame": true, "f_battery": true, "f_shirt": true}

// wear changes the pet: other pictures on the same bones. The page has already put them into the first lines.
// It says whether it did. Before 0.56.2 it asked for the parts of the last one, so nobody could follow Mira and her new hands.
func (g *stage) wear(text string) bool {
	var in struct {
		Id    string
		K     float64 // pixels for one unit, when it is not 1.25
		Parts map[string]struct {
			partInfo
			Sx, Sy int
		}
	}
	if err := json.Unmarshal([]byte(text), &in); err != nil {
		return false
	}
	if whole == nil { // what the first one has is what everybody needs
		whole = map[string]bool{}
		for n := range g.a.Parts {
			whole[n] = !own[n]
		}
	}
	for n, needed := range whole {
		if _, ok := in.Parts[n]; needed && !ok { // not a whole pet
			return false
		}
	}
	for n := range g.a.Parts { // what only the last one had goes: a tail, a mug, other hands
		if !whole[n] {
			delete(g.at, g.a.pic[n])
			delete(g.a.pic, n)
			delete(g.a.Parts, n)
		}
	}
	g.a.K = 1.25
	if in.K > 0 {
		g.a.K = in.K
	}
	if who != in.Id {
		who, turn.soon = in.Id, true
	}
	for n, p := range in.Parts {
		s := &sprite{w: p.W, h: p.H}
		old := g.a.pic[n]
		if n == "brow" {
			if g.brow == nil {
				g.brow = g.a.brow
			}
			old, g.a.brow = g.a.brow, s
		} else {
			g.a.pic[n], g.a.Parts[n] = s, p.partInfo
		}
		if at := g.at[old]; at.x < petW && at.y < petH {
			delete(g.at, old)
		}
		g.at[s] = slot{p.Sx, p.Sy, false, ""}
	}
	if _, ok := in.Parts["brow"]; !ok && g.brow != nil {
		g.a.brow = g.brow
	}
	return true
}

// clothe puts on what the page has loaded, or takes it off. The pictures are already in their place.
func (g *stage) clothe(text string) {
	a := g.a
	for _, l := range [][]*sprite{{a.cap, a.bow}, a.beside, a.cake} {
		for _, s := range l {
			delete(g.at, s)
		}
	}
	a.suit, a.cap, a.bow, a.beside, a.cake = "", nil, nil, nil, nil
	var in struct {
		Suit  string
		Fit   [4]float64
		Bow   bool
		Parts map[string]struct {
			At           [4]float64
			W, H, Sx, Sy int
		}
	}
	if text == "" || json.Unmarshal([]byte(text), &in) != nil {
		return
	}
	fit, a.suit, a.at = in.Fit, in.Suit, map[string][4]float64{}
	outfits[a.suit] = []string{"cap", "bow", "beside"}
	get := func(n string) []*sprite {
		p, ok := in.Parts[n]
		if !ok || n == "bow" && !in.Bow {
			return nil
		}
		s := &sprite{w: p.W, h: p.H}
		g.at[s], a.at[n] = slot{petW + p.Sx, p.Sy, false, ""}, p.At
		return []*sprite{s}
	}
	if s := get("cap"); s != nil {
		a.cap = s[0]
	}
	if s := get("bow"); s != nil {
		a.bow = s[0]
	}
	a.beside = append(get("beside"), get("light")...)
	a.cake = append(get("cake1"), get("cake2")...)
}

func main() {
	g := newStage()
	host := js.Global().Get("zuzuHost")
	head, body := host.Get("head"), host.Get("body")
	drawn := 0
	host.Set("frame", js.FuncOf(func(_ js.Value, v []js.Value) (out any) {
		defer func() { // a mistake in one movement must never stop the pet: the next alert may be smoke
			if r := recover(); r != nil {
				js.Global().Get("console").Call("warn", "the pet stumbled:", fmt.Sprint(r))
				g.play("idle", g.last)
				out = drawn
			}
		}()
		n := g.frame(v[0].Float(), v[1].Float())
		js.CopyBytesToJS(head, floats(g.head[:]))
		js.CopyBytesToJS(body, floats(g.out[:max(1, n)*words]))
		drawn = n
		return n
	}))
	host.Set("play", js.FuncOf(func(_ js.Value, v []js.Value) any {
		var say []string
		for _, w := range v[2:] {
			say = append(say, w.String())
		}
		g.play(v[0].String(), v[1].Float(), say...)
		return nil
	}))
	host.Set("tell", js.FuncOf(func(_ js.Value, v []js.Value) any { g.tell(v[0].String(), v[1].Float()); return nil }))
	host.Set("tune", js.FuncOf(func(_ js.Value, v []js.Value) any {
		g.calm, g.face = v[0].Bool(), "3:04"
		if v[1].Bool() {
			g.face = "15:04"
		}
		g.plain = v[3].Bool()
		if g.s.sc.name == "idle" {
			g.play("idle", v[2].Float())
		}
		return nil
	}))
	host.Set("touch", js.FuncOf(func(_ js.Value, v []js.Value) any {
		g.touch(v[0].String(), v[1].Float(), v[2].Float(), v[3].Float())
		return nil
	}))
	host.Set("wear", js.FuncOf(func(_ js.Value, v []js.Value) any { return g.wear(v[0].String()) }))
	host.Set("habit", js.FuncOf(func(_ js.Value, v []js.Value) any { // this one now
		n, all := len(habits[who]), len(ways())
		if g.s.sc.name != "idle" || g.calm || n == 0 {
			return -1
		}
		if len(v) > 0 && v[0].Type() == js.TypeString { // by its name: "sky" and "mood" when there is one, "home" for somebody who comes
			at, first := -1, all-len(moody())
			switch v[0].String() {
			case "home":
				greets(g.s)
				return turn.kind
			case "sky":
				if first > n {
					at = n
				}
			case "mood":
				if first < all {
					at = first
				}
			}
			if at < 0 {
				return -1
			}
			turn.at, turn.last, turn.kind, beatN = g.s.t, g.s.t, at, -1
			turn.before = at
			return at
		}
		if len(v) > 0 && v[0].Type() == js.TypeNumber {
			k := v[0].Int()
			if k < 0 { // the next one
				k = (turn.before + 1) % n
			}
			turn.at, turn.last, turn.kind, beatN = g.s.t, g.s.t, k%all, -1
			turn.before = turn.kind
		}
		return turn.kind
	}))
	host.Set("have", js.FuncOf(func(_ js.Value, v []js.Value) any { g.have = v[0].String(); return nil }))
	host.Set("clothe", js.FuncOf(func(_ js.Value, v []js.Value) any { g.clothe(v[0].String()); return nil }))
	host.Set("way", js.FuncOf(func(_ js.Value, v []js.Value) any { onRight = v[0].Bool(); return nil })) // where the words are
	host.Set("room", js.FuncOf(func(_ js.Value, v []js.Value) any { roomy = v[0].Bool(); return nil }))
	host.Set("speak", js.FuncOf(func(_ js.Value, v []js.Value) any { g.speak(v[0].String()); return nil }))
	host.Set("sky", js.FuncOf(func(_ js.Value, v []js.Value) any { sky = v[0].String(); return nil }))
	host.Set("mood", js.FuncOf(func(_ js.Value, v []js.Value) any {
		was := mood
		if mood = v[0].String(); mood == "music" && was != mood && turn.kind < 0 { // it hears a song at once
			turn.felt, turn.at = false, math.Min(turn.at, g.s.t+.8)
		}
		return nil
	}))
	host.Set("score", js.FuncOf(func(js.Value, []js.Value) any { return []any{0, 0} })) // the games come with Plus
	host.Set("scene", js.FuncOf(func(js.Value, []js.Value) any { return g.s.sc.name }))
	host.Set("knows", js.FuncOf(func(_ js.Value, v []js.Value) any { return scenes[v[0].String()] != nil })) // the free part has fewer scenes
	host.Set("frozen", js.FuncOf(func(js.Value, []js.Value) any { return false }))
	host.Set("hearts", js.FuncOf(func(js.Value, []js.Value) any { return []any{} }))
	host.Call("ready")
	select {}
}
