// Expo replaces this environment reference at build time.
// @ts-expect-error Expo provides process.env during bundling.
export const API_URL = process.env.EXPO_PUBLIC_API_URL || "http://127.0.0.1:8000";
let jwt: string | null = null;
export const setToken = (v: string | null) => { jwt = v; };
export async function api<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string,string> = { "Content-Type":"application/json", ...((options.headers || {}) as any) };
  if (jwt) headers.Authorization = `Bearer ${jwt}`;
  const response = await fetch(`${API_URL}${path}`, { ...options, headers });
  const raw = await response.text(); let data: any = null;
  try { data = raw ? JSON.parse(raw) : null; } catch { data = raw; }
  if (!response.ok) { const d=data?.detail; throw new Error(Array.isArray(d)?d.map((x:any)=>x.msg).join(", "):d || `HTTP ${response.status}`); }
  return data as T;
}