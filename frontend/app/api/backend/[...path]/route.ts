import { NextRequest, NextResponse } from "next/server";

interface RouteContext {
  params: Promise<{ path: string[] }>;
}

async function proxy(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  const backendUrl =
    process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000";
  const target = new URL(`/api/${path.join("/")}`, backendUrl);
  target.search = request.nextUrl.search;

  const headers = new Headers();
  const contentType = request.headers.get("content-type");
  const cookie = request.headers.get("cookie");
  const csrfToken = request.headers.get("x-csrf-token");
  if (contentType) headers.set("content-type", contentType);
  if (cookie) headers.set("cookie", cookie);
  if (csrfToken) headers.set("x-csrf-token", csrfToken);

  try {
    const backendResponse = await fetch(target, {
      method: request.method,
      headers,
      body:
        request.method === "GET" || request.method === "HEAD"
          ? undefined
          : await request.arrayBuffer(),
      cache: "no-store",
      signal: AbortSignal.timeout(120_000),
    });
    const response = new NextResponse(await backendResponse.arrayBuffer(), {
      status: backendResponse.status,
      headers: {
        "content-type":
          backendResponse.headers.get("content-type") ?? "application/json",
      },
    });
    for (const setCookie of backendResponse.headers.getSetCookie()) {
      response.headers.append("set-cookie", setCookie);
    }
    for (const name of [
      "content-disposition",
      "x-content-type-options",
      "content-security-policy",
    ]) {
      const value = backendResponse.headers.get(name);
      if (value) response.headers.set(name, value);
    }
    return response;
  } catch {
    return NextResponse.json(
      {
        error: {
          code: "BACKEND_UNAVAILABLE",
          message: "Không thể kết nối backend.",
          details: null,
        },
      },
      { status: 503 },
    );
  }
}

export const GET = proxy;
export const POST = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
