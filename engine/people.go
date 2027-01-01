package main

const mira, radio = "mira", "radio"

var (
	folk         = map[string]bool{astronaut: true}
	hips         float64
	carry        struct{ x, y float64 }
	holds, asked wishes

	theirs map[string]map[string]func(s *show, p *pose, t float64)
)

type wishes struct {
	cup, sip float64
	hand     [2]string
	sway     [2]float64
}

func hold(i int, kind string, sway float64) {}
