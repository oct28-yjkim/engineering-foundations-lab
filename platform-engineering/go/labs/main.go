// Local controller exercise. Uses neither kubeconfig nor cloud credentials.
package main

import (
	"context"
	"errors"
	"flag"
	"fmt"
	"os"
	"sync"
	"sync/atomic"
)

type Store interface {
	Read(context.Context, string) (int, bool, error)
	Put(context.Context, string, int) error
}

func reconcile(ctx context.Context, s Store, key string, target int) (bool, error) {
	if key == "" || target < 0 {
		return false, errors.New("invalid target")
	}
	current, found, err := s.Read(ctx, key)
	if err != nil || (found && current == target) {
		return false, err
	}
	if err := s.Put(ctx, key, target); err != nil {
		return false, err
	}
	return true, nil
}

var errLost = errors.New("response lost after write")

type memory struct {
	mu       sync.Mutex
	data     map[string]int
	writes   int
	loseNext bool
}

func (m *memory) Read(ctx context.Context, k string) (int, bool, error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	v, ok := m.data[k]
	return v, ok, ctx.Err()
}

func (m *memory) Put(ctx context.Context, k string, n int) error {
	m.mu.Lock()
	defer m.mu.Unlock()
	if err := ctx.Err(); err != nil {
		return err
	}
	m.data[k] = n
	m.writes++
	if m.loseNext {
		m.loseNext = false
		return errLost
	}
	return nil
}

// All job names in this exercise are independent. A real work queue must
// serialize the same key or use revision checks at the storage boundary.
func pool(ctx context.Context, jobs []string, workers int, work func(context.Context, string) error) (int, error) {
	if workers < 1 {
		return 0, errors.New("worker count must be positive")
	}
	ctx, cancel := context.WithCancel(ctx)
	defer cancel()
	var wg sync.WaitGroup
	var done atomic.Int64
	var first error
	var once sync.Once
	queue := make(chan string)
	for i := 0; i < workers; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for k := range queue {
				if ctx.Err() != nil {
					return
				}
				if err := work(ctx, k); err != nil {
					once.Do(func() { first = err; cancel() })
					return
				}
				done.Add(1)
			}
		}()
	}
send:
	for _, key := range jobs {
		select {
		case <-ctx.Done():
			break send
		case queue <- key:
		}
	}
	close(queue)
	wg.Wait()
	if first != nil {
		return int(done.Load()), first
	}
	return int(done.Load()), ctx.Err()
}

func plan(current, target int) (int, int) {
	return max(0, target-current), max(0, current-target)
}

func main() {
	mode := flag.String("mode", "plan", "plan, pool or retry")
	target := flag.Int("target", 3, "desired replicas, 0..10")
	stop := flag.Bool("cancel", false, "cancel before dispatch")
	flag.Parse()
	if *target < 0 || *target > 10 {
		fmt.Fprintln(os.Stderr, "target outside 0..10")
		os.Exit(2)
	}
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	s := &memory{data: make(map[string]int)}
	switch *mode {
	case "plan":
		add, remove := plan(2, *target)
		fmt.Printf("add=%d remove=%d\n", add, remove)
	case "pool":
		if *stop {
			cancel()
		}
		n, err := pool(ctx, []string{"east", "west", "test"}, 2, func(c context.Context, key string) error {
			_, err := reconcile(c, s, key, *target)
			return err
		})
		fmt.Printf("done=%d canceled=%t\n", n, errors.Is(err, context.Canceled))
		if err != nil && !errors.Is(err, context.Canceled) {
			panic(err)
		}
	case "retry":
		s.loseNext = true
		_, err := reconcile(ctx, s, "books", *target)
		if !errors.Is(err, errLost) {
			panic("expected simulated loss")
		}
		changed, err := reconcile(ctx, s, "books", *target)
		if err != nil {
			panic(err)
		}
		fmt.Printf("writes=%d retry_changed=%t replicas=%d\n", s.writes, changed, s.data["books"])
	default:
		fmt.Fprintln(os.Stderr, "unknown mode")
		os.Exit(2)
	}
}
