import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
import { ref } from "vue";
export const lang = ref(Number(localStorage.getItem("language")) || 0);
export const error = ref("");
let id = 0;
const pending = new Map<
  number,
  { resolve: (v: any) => void; reject: (error: Error) => void }
>();
export async function connect(handler: (event: string, value: any) => void) {
  await listen<{ event: string; value: any }>(
    "lab",
    ({ payload: { event, value } }) => {
      if (event === "offline") {
        for (const job of pending.values()) job.reject(Error("Engine offline"));
        pending.clear();
      }
      if (event !== "reply") return handler(event, value);
      const job = pending.get(value.id);
      pending.delete(value.id);
      if (value.error) job?.reject(Error(value.error));
      else job?.resolve(value.result);
    },
  );
}
export function ask(
  op: string,
  data: Record<string, unknown> = {},
): Promise<any> {
  const request = { ...data, id: ++id, op, lang: lang.value };
  return new Promise((resolve, reject) => {
    pending.set(request.id, { resolve, reject });
    invoke("send", { request }).catch((e) => {
      pending.delete(request.id);
      reject(e);
    });
  });
}
