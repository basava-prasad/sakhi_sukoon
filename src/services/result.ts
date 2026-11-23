export type ServiceResult<T> =
  | { data: T; error: null }
  | { data: null; error: string };

export const ok = <T>(data: T): ServiceResult<T> => ({ data, error: null });
export const fail = <T = never>(error: { message: string } | string): ServiceResult<T> => ({
  data: null,
  error: typeof error === "string" ? error : error.message,
});
