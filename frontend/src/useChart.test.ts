import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { Conflict, Unreachable } from "./api";
import { finish, settled } from "./useChart";

beforeEach(() => { vi.useFakeTimers(); });
afterEach(() => { vi.useRealTimers(); });

test("what was corrected just before leaving a song is stored when the program answers again", async () => {
  let there = false;
  const flush = vi.fn(async () => { if (!there) throw new Unreachable(); });
  const done = vi.fn();
  void finish("a", flush).then(done);
  await vi.advanceTimersByTimeAsync(9000);
  expect(flush).toHaveBeenCalledTimes(3);
  there = true;
  await settled("a"); // opening the song again does not wait for the next attempt
  expect(flush).toHaveBeenCalledTimes(4);
  await vi.advanceTimersByTimeAsync(4000);
  expect(done).toHaveBeenCalled();
  await settled("a");
  expect(flush).toHaveBeenCalledTimes(5);
});

test("a song that somebody else corrected is not tried again", async () => {
  const flush = vi.fn(async () => { throw new Conflict(); });
  await finish("a", flush);
  await vi.advanceTimersByTimeAsync(9000);
  expect(flush).toHaveBeenCalledTimes(1);
});
