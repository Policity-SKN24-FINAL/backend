import multiprocessing

# 바인딩
bind        = "0.0.0.0:8000"

# 워커 수 — CPU 코어 * 2 + 1 (컨테이너 환경에서 2~4가 적당)
workers     = min(multiprocessing.cpu_count() * 2 + 1, 4)
worker_class = "sync"        # Django는 sync 워커
threads     = 2              # 워커당 스레드
timeout     = 120            # AI 에이전트 응답 대기를 고려해 넉넉하게
graceful_timeout = 30
keepalive   = 5

# 로깅
accesslog   = "-"            # stdout
errorlog    = "-"            # stderr
loglevel    = "info"
access_log_format = '%(h)s "%(r)s" %(s)s %(b)s %(M)sms'

# 프로세스
preload_app = True           # 워커 fork 전에 앱 로드 (메모리 절약)
max_requests        = 1000   # 메모리 누수 방지용 워커 재시작
max_requests_jitter = 100