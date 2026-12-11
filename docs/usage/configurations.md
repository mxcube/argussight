# Managing Configuration Files

---
## Root Configuration

### Log directory

`log_dir` sets the directory that argussight writes its log files to. It is optional and defaults to `logs`. Relative paths start at the directory argussight is started from.

```yaml
log_dir: "logs"
```

The `Spawner`, the `GRPC Server`, the `Stream-Layer` and each type of video process write to their own log file in this directory. `Shared_logs.log` collects the logs of all of them.
