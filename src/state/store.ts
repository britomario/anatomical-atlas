import { useEffect, useLayoutEffect, useRef, useState } from 'preact/hooks';

export interface Store<T extends object> {
  get(): T;
  set(patch: Partial<T> | ((state: T) => Partial<T>)): void;
  subscribe(listener: (state: T, previous: T) => void): () => void;
}

export function createStore<T extends object>(initial: T): Store<T> {
  let state = initial;
  const listeners = new Set<(state: T, previous: T) => void>();
  return {
    get: () => state,
    set(patch) {
      const next = typeof patch === 'function' ? patch(state) : patch;
      if ((Object.keys(next) as (keyof T)[]).every((k) => Object.is(state[k], next[k]))) return;
      const previous = state;
      state = { ...state, ...next };
      for (const l of [...listeners]) l(state, previous);
    },
    subscribe(listener) {
      listeners.add(listener);
      return () => void listeners.delete(listener);
    },
  };
}

/** Re-renders only when the selected slice changes. */
export function useStore<T extends object, R>(store: Store<T>, select: (state: T) => R): R {
  const [, force] = useState(0);
  const value = select(store.get());
  const latest = useRef({ value, select });
  useLayoutEffect(() => {
    latest.current = { value, select };
  });
  useEffect(() => {
    const check = () => {
      if (!Object.is(latest.current.select(store.get()), latest.current.value)) force((n) => n + 1);
    };
    check();
    return store.subscribe(check);
  }, [store]);
  return value;
}
