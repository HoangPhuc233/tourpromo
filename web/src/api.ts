const KEY = "tourpromo_staff";

export interface Staff {
  name: string;
  key: string;
}

export const staffStore = {
  get(): Staff | null {
    const raw = sessionStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as Staff) : null;
  },
  set: (s: Staff) => sessionStorage.setItem(KEY, JSON.stringify(s)),
  clear: () => sessionStorage.removeItem(KEY),
};

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

type Detail = string | { msg: string; loc?: (string | number)[] }[] | undefined;

function readDetail(detail: Detail, status: number): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail[0].msg.replace(/^Value error, /, "");
  }
  return status >= 500 ? "Máy chủ đang lỗi, thử lại sau" : `Lỗi ${status}`;
}

export async function api<T>(
  path: string,
  options: { method?: string; body?: unknown; staff?: Staff } = {},
): Promise<T> {
  const staff = options.staff ?? staffStore.get();
  const headers: Record<string, string> = {};
  if (staff) {
    headers["X-Admin-Key"] = staff.key;
    // Header HTTP chỉ nhận ký tự ASCII nên mã hoá tên có dấu.
    headers["X-Actor"] = encodeURIComponent(staff.name);
  }
  if (options.body !== undefined) headers["Content-Type"] = "application/json";

  let res: Response;
  try {
    res = await fetch("/api" + path, {
      method: options.method ?? "GET",
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    });
  } catch {
    throw new ApiError(0, "Không kết nối được TourPromo. Service đã chạy chưa?");
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, readDetail(data?.detail, res.status));
  return data as T;
}
