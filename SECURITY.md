# Security Policy

## Supported versions

Only the latest release receives security fixes.

## Reporting a vulnerability

Please do not open a public issue for a security problem.

Use GitHub private vulnerability reporting instead:
go to the [Security tab](https://github.com/SilvunDev/tldhunt/security) of the repository
and choose **Report a vulnerability**.

Include the version, a description of the problem and steps to reproduce it.
You will get a reply through the same private thread.

## Scope

`tldhunt` only talks to public services (IANA, Public Suffix List, Cloudflare DNS-over-HTTPS,
registry RDAP/WHOIS servers) and to the domains it scans. It never sends secrets or local files.
