# Security policy

This experimental beta targets local, synthetic SQS tests. Report issues
affecting the current candidate or main. There is no supported production
branch or guaranteed response time.

## Report privately

GitHub private vulnerability reporting was **enabled** when verified on
2026-12-16. [Report a vulnerability privately](https://github.com/thanmai-commits/cloudflow-guard/security/advisories/new)
or open the [Security tab](https://github.com/thanmai-commits/cloudflow-guard/security)
and select **Report a vulnerability**.

If the form becomes unavailable, open a
[minimal contact request](https://github.com/thanmai-commits/cloudflow-guard/issues/new)
titled “Request for private security contact”. Wait for a verified maintainer
to arrange a confidential channel.
Keep vulnerabilities, affected resources, logs and reproduction steps out
of public issues and pull requests.

In private, include the version or commit, platform, impact and smallest
synthetic reproduction. Remove secrets, personal paths and real customer
data. Revoke exposed credentials immediately. Coordinate disclosure after
a fix is available.

## Trust boundary

Use a dedicated Floci instance on loopback. The local listener, checkout,
report root and explicitly selected Python adapter must be trusted. Workers
run as you and can access files and networks. Never run an unreviewed worker
on a privileged machine. Treat reports as potentially sensitive, particularly
scenario names. See [security review and limits](docs/AUDIT.md).
