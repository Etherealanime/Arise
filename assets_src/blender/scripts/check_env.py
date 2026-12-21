try:
    import PIL
    print("PIL available:", PIL.__version__)
except Exception as e:
    print("PIL NOT available:", e)
try:
    import zlib, struct
    print("zlib/struct ok")
except Exception as e:
    print("zlib/struct NOT available:", e)
