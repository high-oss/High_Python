"""HSLog — SDK logging, mirroring the DEBUG_LEVEL-guarded file logging the other
HyperSync SDKs use (Go/Java/C#/PHP). Dart's hslog is threadbare (error/info/debug
only); this adds the full contract:

  - Levels 0..3 (set via set_debug_level) gate the d1/d2/d3 trace helpers, exactly
    like JS `if (DEBUG_LEVEL >= HSDebugLevel.LVLx) log.debug(...)`.
  - info/warn/error/fatal are always emitted.
  - Everything goes to a rolling file under logs/ (nothing to stdout, parity with
    the JS console being the only sink there); an optional on_log hook mirrors the
    JS onLog callback.
"""
import logging
import os
import time


class HSLog:
    DEBUG_OFF = 0
    DEBUG_LVL1 = 1
    DEBUG_LVL2 = 2
    DEBUG_LVL3 = 3

    _debug_level = 0
    _logger = None
    on_log = None  # optional: callable(str) -> None (JS onLog parity)

    @classmethod
    def _get(cls):
        if cls._logger is None:
            logger = logging.getLogger("pythonsdk")
            logger.setLevel(logging.DEBUG)
            logger.propagate = False
            if not logger.handlers:
                try:
                    os.makedirs("logs", exist_ok=True)
                    handler = logging.FileHandler(os.path.join("logs", "pythonsdk.log"))
                except Exception:
                    handler = logging.NullHandler()
                handler.setFormatter(logging.Formatter("%(message)s"))
                logger.addHandler(handler)
            cls._logger = logger
        return cls._logger

    @classmethod
    def set_debug_level(cls, n):
        """Set the 0..3 debug level (mirrors HSLogger.setDebugLevel)."""
        if not isinstance(n, int) or n < 0 or n > 3:
            return
        cls._debug_level = n

    @classmethod
    def get_debug_level(cls):
        return cls._debug_level

    @classmethod
    def _emit(cls, level_name, message):
        line = "[%d] [%s] [pythonsdk] - %s" % (int(time.time() * 1000), level_name, message)
        try:
            cls._get().info(line)
        except Exception:
            pass
        if cls.on_log is not None:
            try:
                cls.on_log(line)
            except Exception:
                pass

    # DEBUG_LEVEL-guarded traces (JS d1/d2/d3).
    @classmethod
    def d1(cls, message):
        if cls._debug_level >= cls.DEBUG_LVL1:
            cls._emit("DEBUG", message)

    @classmethod
    def d2(cls, message):
        if cls._debug_level >= cls.DEBUG_LVL2:
            cls._emit("DEBUG", message)

    @classmethod
    def d3(cls, message):
        if cls._debug_level >= cls.DEBUG_LVL3:
            cls._emit("DEBUG", message)

    # Always-on levels.
    @classmethod
    def info(cls, message):
        cls._emit("INFO", message)

    @classmethod
    def warn(cls, message):
        cls._emit("WARN", message)

    @classmethod
    def error(cls, message):
        cls._emit("ERROR", message)

    @classmethod
    def fatal(cls, message):
        cls._emit("FATAL", message)
