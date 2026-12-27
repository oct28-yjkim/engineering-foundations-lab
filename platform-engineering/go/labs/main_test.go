package main

import (
	"context"
	"errors"
	"testing"
)

func TestPlan(t *testing.T) {
	for _, x := range [][4]int{{2, 1, 0, 1}, {2, 2, 0, 0}, {2, 3, 1, 0}} {
		a, b := plan(x[0], x[1])
		if a != x[2] || b != x[3] {
			t.Fatal(x)
		}
	}
}

func TestPool(t *testing.T) {
	keys := []string{"a", "b", "c"}
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	s := &memory{data: map[string]int{}}
	f := func(ctx context.Context, k string) error { return s.Put(ctx, k, 3) }
	n, err := pool(ctx, keys, 2, f)
	if err != nil || n != 3 || len(s.data) != 3 {
		t.Fatal(n, err)
	}
	cancel()
	if n, err := pool(ctx, keys, 2, f); n != 0 || !errors.Is(err, context.Canceled) {
		t.Fatal(n, err)
	}
	if _, err := pool(ctx, keys, 0, f); err == nil {
		t.Fatal("zero workers")
	}
}

func TestFailure(t *testing.T) {
	n, err := pool(context.Background(), []string{"a", "b", "c"}, 2,
		func(context.Context, string) error { return errLost })
	if n != 0 || !errors.Is(err, errLost) {
		t.Fatal(n, err)
	}
}

func TestReconcile(t *testing.T) {
	ctx := context.Background()
	s := &memory{data: map[string]int{}, loseNext: true}
	if _, err := reconcile(ctx, s, "a", 0); !errors.Is(err, errLost) {
		t.Fatal(err)
	}
	if changed, err := reconcile(ctx, s, "a", 0); err != nil || changed || s.writes != 1 {
		t.Fatal("duplicate write")
	}
	if changed, err := reconcile(ctx, s, "a", 3); err != nil || !changed || s.data["a"] != 3 {
		t.Fatal("drift")
	}
	if _, err := reconcile(ctx, s, "a", -1); err == nil {
		t.Fatal("negative")
	}
}

func TestCancelDuringWork(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	var started, exited int
	work := func(ctx context.Context, key string) error {
		started++
		defer func() { exited++ }()
		cancel()
		<-ctx.Done()
		return ctx.Err()
	}
	n, err := pool(ctx, []string{"east", "west"}, 1, work)
	if !errors.Is(err, context.Canceled) || n != 0 || started != 1 || exited != 1 {
		t.Fatalf("done=%d started=%d exited=%d error=%v", n, started, exited, err)
	}
}
