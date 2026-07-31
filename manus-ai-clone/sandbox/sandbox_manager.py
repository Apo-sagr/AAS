# ============================================================
# sandbox/sandbox_manager.py — مدير البيئة المعزولة
# يدير إنشاء وتشغيل البيئة المعزولة (Docker أو E2B)
# ============================================================
"""مدير البيئة المعزولة — يحاكي بيئة Manus AI"""

import os
import subprocess
import time
import logging
from typing import Optional, Dict, Any
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class BaseSandbox(ABC):
    """الواجهة الأساسية للبيئة المعزولة"""

    @abstractmethod
    def create(self) -> str:
        """إنشاء بيئة معزولة جديدة وإرجاع معرف الجلسة"""
        pass

    @abstractmethod
    def exec_command(self, session_id: str, command: str, timeout: int = 60) -> Dict[str, Any]:
        """تنفيذ أمر في البيئة المعزولة"""
        pass

    @abstractmethod
    def write_file(self, session_id: str, path: str, content: str) -> bool:
        """كتابة ملف في البيئة المعزولة"""
        pass

    @abstractmethod
    def read_file(self, session_id: str, path: str) -> Optional[str]:
        """قراءة ملف من البيئة المعزولة"""
        pass

    @abstractmethod
    def destroy(self, session_id: str) -> bool:
        """تدمير البيئة المعزولة"""
        pass


class DockerSandbox(BaseSandbox):
    """
    بيئة معزولة باستخدام Docker مع عزل الشبكة وحدود الموارد و seccomp.
    """

    def __init__(self, image: str = "manus-sandbox:latest"):
        self.image = image
        self.containers: Dict[str, str] = {}  # session_id -> container_id
        self._cleanup_registered = False
        self._register_cleanup()

    def _register_cleanup(self):
        """يسجّل دالة تنظيف تلقائي عند خروج البرنامج."""
        if self._cleanup_registered:
            return
        import atexit
        atexit.register(self._cleanup_all)
        self._cleanup_registered = True

    def _cleanup_all(self):
        """ينظّف جميع الحاويات النشطة عند خروج البرنامج."""
        for session_id in list(self.containers.keys()):
            try:
                self.destroy(session_id)
            except Exception:
                pass

    def _get_seccomp_path(self) -> str:
        """يرجع مسار ملف seccomp profile، وينشئه إذا لزم."""
        seccomp_path = "/tmp/manus_seccomp.json"
        if not os.path.exists(seccomp_path):
            seccomp_profile = {
                "defaultAction": "SCMP_ACT_ERRNO",
                "architectures": ["SCMP_ARCH_X86_64", "SCMP_ARCH_X86"],
                "syscalls": [
                    {
                        "names": [
                            "accept", "accept4", "access", "bind", "brk", "capget",
                            "capset", "chdir", "chmod", "chown", "clock_gettime",
                            "clone", "close", "connect", "dup", "dup2", "epoll_create",
                            "epoll_create1", "epoll_ctl", "epoll_wait", "eventfd2",
                            "execve", "exit", "exit_group", "faccessat", "fadvise64",
                            "fchmod", "fchmodat", "fchown", "fchownat", "fcntl", "fdatasync",
                            "fork", "fstat", "fstatfs", "ftruncate", "futex", "getcwd",
                            "getdents64", "getegid", "geteuid", "getgid", "getpeername",
                            "getpgid", "getpid", "getppid", "getrandom", "getresgid",
                            "getresuid", "getrlimit", "getsockname", "getsockopt", "gettid",
                            "gettimeofday", "getuid", "ioctl", "listen", "lseek", "lstat",
                            "mkdir", "mkdirat", "mmap", "mprotect", "munmap", "nanosleep",
                            "newfstatat", "open", "openat", "pipe", "pipe2", "poll",
                            "ppoll", "prctl", "pread64", "pwrite64", "read", "readv",
                            "recvfrom", "recvmsg", "rename", "renameat", "rseq", "rt_sigaction",
                            "rt_sigpending", "rt_sigprocmask", "rt_sigreturn", "select",
                            "sendfile", "sendmmsg", "sendmsg", "sendto", "set_robust_list",
                            "set_tid_address", "setgid", "setgroups", "setsockopt", "setuid",
                            "sigaltstack", "socket", "socketpair", "stat", "statfs", "statx",
                            "sysinfo", "umask", "uname", "unlink", "unlinkat", "utimensat",
                            "wait4", "waitid", "write", "writev",
                        ],
                        "action": "SCMP_ACT_ALLOW",
                    },
                ],
            }
            with open(seccomp_path, "w") as f:
                import json
                json.dump(seccomp_profile, f)
        return seccomp_path

    def create(self, network_isolated: bool = True, memory_limit: str = "1g",
               cpu_limit: str = "1.0", pids_limit: int = 256) -> str:
        """
        إنشاء حاوية Docker معزولة مع:
        - عزل الشبكة (شبكة منفصلة بدون وصول خارجي)
        - حدود الموارد (memory, cpu, pids)
        - seccomp profile (تقييد استدعاءات النظام)
        - auto-cleanup (تنظيف تلقائي عند الخروج)
        """
        session_id = f"session_{int(time.time())}_{os.urandom(4).hex()}"
        try:
            cmd = [
                "docker", "run", "-d",
                "--name", session_id,
                "-v", "sandbox-data:/home/ubuntu/workspace",
            ]

            # حدود الموارد
            cmd.extend([
                "--memory", memory_limit,
                "--memory-swap", memory_limit,
                "--cpus", cpu_limit,
                "--pids-limit", str(pids_limit),
                "--ulimit", "nofile=1024:1024",
                "--ulimit", "nproc=256:256",
                "--tmpfs", "/tmp:rw,size=256m",
            ])

            # عزل الشبكة
            if network_isolated:
                network_name = f"manus_net_{session_id[:15]}"
                try:
                    subprocess.run(
                        ["docker", "network", "create", "--internal", network_name],
                        capture_output=True, text=True, timeout=10
                    )
                    cmd.extend(["--network", network_name])
                except Exception:
                    cmd.extend(["--network", "none"])

            # seccomp profile
            try:
                seccomp_path = self._get_seccomp_path()
                if os.path.exists(seccomp_path):
                    cmd.extend(["--security-opt", f"seccomp={seccomp_path}"])
            except Exception:
                pass

            # capability dropping
            cmd.extend([
                "--cap-drop", "ALL",
                "--cap-add", "CHOWN",
                "--cap-add", "DAC_OVERRIDE",
                "--cap-add", "FOWNER",
                "--cap-add", "SETGID",
                "--cap-add", "SETUID",
                "--cap-add", "NET_BIND_SERVICE",
            ])

            cmd.extend([self.image, "sleep", "infinity"])

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode == 0:
                container_id = result.stdout.strip()
                self.containers[session_id] = container_id
                logger.info(f"تم إنشاء الحاوية المعزولة: {session_id} ({container_id})")
                logger.info(f"  - memory_limit: {memory_limit}, cpu_limit: {cpu_limit}")
                logger.info(f"  - pids_limit: {pids_limit}, network_isolated: {network_isolated}")
                return session_id
            else:
                logger.error(f"فشل إنشاء الحاوية: {result.stderr}")
                raise RuntimeError(f"فشل إنشاء الحاوية: {result.stderr}")
        except Exception as e:
            logger.error(f"خطأ في إنشاء الحاوية: {e}")
            raise

    def exec_command(self, session_id: str, command: str, timeout: int = 60) -> Dict[str, Any]:
        """تنفيذ أمر داخل الحاوية"""
        if session_id not in self.containers:
            return {"success": False, "error": "الجلسة غير موجودة", "output": ""}

        container_id = self.containers[session_id]
        try:
            result = subprocess.run(
                ["docker", "exec", container_id, "bash", "-c", command],
                capture_output=True, text=True, timeout=timeout
            )
            return {
                "success": result.returncode == 0,
                "output": result.stdout,
                "error": result.stderr,
                "exit_code": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "انتهت المهلة الزمنية", "output": ""}
        except Exception as e:
            return {"success": False, "error": str(e), "output": ""}

    def write_file(self, session_id: str, path: str, content: str) -> bool:
        """كتابة ملف داخل الحاوية"""
        if session_id not in self.containers:
            return False
        container_id = self.containers[session_id]
        try:
            dir_path = os.path.dirname(path)
            if dir_path:
                self.exec_command(session_id, f"mkdir -p {dir_path}")
            process = subprocess.run(
                ["docker", "exec", "-i", container_id, "tee", path],
                input=content, capture_output=True, text=True, timeout=10
            )
            return process.returncode == 0
        except Exception as e:
            logger.error(f"خطأ في كتابة الملف: {e}")
            return False

    def read_file(self, session_id: str, path: str) -> Optional[str]:
        """قراءة ملف من الحاوية"""
        if session_id not in self.containers:
            return None
        container_id = self.containers[session_id]
        try:
            result = subprocess.run(
                ["docker", "exec", container_id, "cat", path],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                return result.stdout
            return None
        except Exception as e:
            logger.error(f"خطأ في قراءة الملف: {e}")
            return None

    def destroy(self, session_id: str) -> bool:
        """تدمر الحاوية وتنظّف الشبكة المرتبطة بها"""
        if session_id not in self.containers:
            return False
        container_id = self.containers[session_id]
        try:
            subprocess.run(["docker", "stop", container_id], timeout=30)
            subprocess.run(["docker", "rm", "-f", container_id], timeout=30)
            # تنظيف الشبكة المعزولة
            network_name = f"manus_net_{session_id[:15]}"
            subprocess.run(["docker", "network", "rm", network_name],
                          capture_output=True, timeout=10)
            del self.containers[session_id]
            logger.info(f"تم تدمير الحاوية وتنظيف الموارد: {session_id}")
            return True
        except Exception as e:
            logger.error(f"خطأ في تدمير الحاوية: {e}")
            return False


class E2BSandbox(BaseSandbox):
    """بيئة معزولة باستخدام E2B (Firecracker microVMs)"""

    def __init__(self, api_key: str, template: str = "code-interpreter"):
        try:
            import e2b
            self.e2b = e2b
            self.api_key = api_key
            self.template = template
            self.sessions: Dict[str, Any] = {}
        except ImportError:
            raise ImportError("e2b غير مثبت. قم بتشغيل: pip install e2b")

    def create(self) -> str:
        """إنشاء بيئة E2B جديدة"""
        session_id = f"e2b_{int(time.time())}_{os.urandom(4).hex()}"
        try:
            sandbox = self.e2b.Sandbox.create(
                api_key=self.api_key,
                template=self.template
            )
            self.sessions[session_id] = sandbox
            logger.info(f"تم إنشاء بيئة E2B: {session_id}")
            return session_id
        except Exception as e:
            logger.error(f"فشل إنشاء بيئة E2B: {e}")
            raise

    def exec_command(self, session_id: str, command: str, timeout: int = 60) -> Dict[str, Any]:
        """تنفيذ أمر في بيئة E2B"""
        if session_id not in self.sessions:
            return {"success": False, "error": "الجلسة غير موجودة", "output": ""}
        sandbox = self.sessions[session_id]
        try:
            result = sandbox.commands.run(command, timeout=timeout)
            return {
                "success": result.exit_code == 0,
                "output": result.stdout,
                "error": result.stderr,
                "exit_code": result.exit_code
            }
        except Exception as e:
            return {"success": False, "error": str(e), "output": ""}

    def write_file(self, session_id: str, path: str, content: str) -> bool:
        """كتابة ملف في بيئة E2B"""
        if session_id not in self.sessions:
            return False
        sandbox = self.sessions[session_id]
        try:
            sandbox.files.write(path, content)
            return True
        except Exception as e:
            logger.error(f"خطأ في كتابة الملف في E2B: {e}")
            return False

    def read_file(self, session_id: str, path: str) -> Optional[str]:
        """قراءة ملف من بيئة E2B"""
        if session_id not in self.sessions:
            return None
        sandbox = self.sessions[session_id]
        try:
            return sandbox.files.read(path)
        except Exception as e:
            logger.error(f"خطأ في قراءة الملف من E2B: {e}")
            return None

    def destroy(self, session_id: str) -> bool:
        """إغلاق بيئة E2B"""
        if session_id not in self.sessions:
            return False
        try:
            self.sessions[session_id].close()
            del self.sessions[session_id]
            logger.info(f"تم إغلاق بيئة E2B: {session_id}")
            return True
        except Exception as e:
            logger.error(f"خطأ في إغلاق بيئة E2B: {e}")
            return False


class LocalSandbox(BaseSandbox):
    """بيئة محلية بسيطة (للتطوير والاختبار فقط)"""

    def __init__(self):
        self.base_dir = "/tmp/manus_local_sandbox"
        os.makedirs(self.base_dir, exist_ok=True)

    def create(self) -> str:
        session_id = f"local_{int(time.time())}"
        session_dir = os.path.join(self.base_dir, session_id)
        os.makedirs(session_dir, exist_ok=True)
        self.current_dir = session_dir
        return session_id

    def exec_command(self, session_id: str, command: str, timeout: int = 60) -> Dict[str, Any]:
        try:
            result = subprocess.run(
                command, shell=True, capture_output=True, text=True,
                timeout=timeout, cwd=getattr(self, 'current_dir', '/tmp')
            )
            return {
                "success": result.returncode == 0,
                "output": result.stdout,
                "error": result.stderr,
                "exit_code": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "انتهت المهلة الزمنية", "output": ""}

    def write_file(self, session_id: str, path: str, content: str) -> bool:
        try:
            full_path = os.path.join(self.current_dir, path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        except Exception:
            return False

    def read_file(self, session_id: str, path: str) -> Optional[str]:
        try:
            full_path = os.path.join(self.current_dir, path)
            with open(full_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception:
            return None

    def destroy(self, session_id: str) -> bool:
        return True


def create_sandbox(provider: str = "docker", **kwargs) -> BaseSandbox:
    """مصنع لإنشاء البيئة المعزولة المناسبة"""
    if provider == "e2b":
        return E2BSandbox(api_key=kwargs.get("api_key", ""))
    elif provider == "docker":
        return DockerSandbox(image=kwargs.get("image", "manus-sandbox:latest"))
    elif provider == "local":
        return LocalSandbox()
    else:
        raise ValueError(f"مزود غير معروف: {provider}")
