#!/usr/bin/perl
# settings.json runs this around Read, Grep, Write and Edit calls and after Bash ones. It passes a call no rule can match and
# hands every other one, unread, to the Python that decides it: Python takes about 400 ms to start and load on a busy
# machine, this about 80, and nearly every call ends here.
#
#   guard.pl read   before Read and Grep: process_guard.py --read
#   guard.pl edit   before Write and Edit: process_guard.py
#   guard.pl scan   after a call: secret_scan.py
#
# It never refuses. It passes only a path, an edit or an output that holds none of the text those rules need; anything it
# cannot read, and any error here, goes to Python.
use strict;

my $mode = shift // '';
my $dir = $0;
while (defined(my $to = readlink $dir)) { $dir = $to =~ m{^/} ? $to : ($dir =~ s{[^/]*$}{}r) . $to }
$dir =~ s{/?[^/]*$}{};
$dir = '.' if $dir eq '';

local $/;
my $in = <STDIN> // '';
my %MODE = (read => \&reads, edit => \&edit, scan => \&scan);
exit 0 if $MODE{$mode} && eval { $MODE{$mode}->() };

pipe(my $out, my $feed) or stop();
my $child = fork() // stop();
if (!$child) { close $out; print $feed $in; close $feed; exit 0 }
close $feed;
open(STDIN, '<&', $out) or stop();
exec 'python3', '-S', $mode eq 'scan' ? "$dir/secret_scan.py" : ("$dir/process_guard.py", $mode eq 'read' ? '--read' : ());
stop();

sub stop { print STDERR "guard.pl could not start the guard: $!\n"; exit 2 }

sub config { open(my $f, '<', "$ENV{HOME}/.claude/guard-config.json") or return ''; <$f> }

# The strings in a JSON text, decoded.
sub strings {
    my @s = $_[0] =~ /"((?:[^"\\]|\\.)*)"/gs;
    my %escape = (n => "\n", t => "\t", r => "\r", b => "\b", f => "\f");
    for (@s) { die if /\\u/; s{\\(.)}{$escape{$1} // $1}ges }
    @s;
}

# The one string value of a payload key; a repeated key or another type is for Python.
sub value {
    my @v = $in =~ /(?<!\\)"$_[0]"\s*:\s*("(?:[^"\\]|\\.)*"|[^\s"])/gs;
    die if @v != 1 || $v[0] !~ /^"/;
    (strings($v[0]))[0];
}

# Text that every path process_guard_secrets.py refuses holds.
sub credential {
    my ($config, @own) = config();
    for my $key (qw(secret_dirs credential_files)) {
        next unless $config =~ /"$key"/;
        $config =~ /"$key"\s*:\s*\[([^\]]*)\]/ or die;
        for (strings($1)) { s/\*.*//s; s{^/+|/+$}{}g; length or die; push @own, quotemeta }
    }
    my $names = join '|', '\.env', 'environ', '\.netrc', 'git-credentials', '\.pgpass', 'credentials', '\.docker/', '\.kube/',
        'gh/hosts', '\.codex/', '\.ssh/', 'vault', @own;
    qr/$names/;
}

sub reads {
    die if $in =~ /\\u00[2-7]/;
    my $grep = $in =~ /"tool_name"\s*:\s*"Grep"/;
    return 1 if $grep && ($in !~ /"content"/ || $in !~ /"path"/);  # names and counts print no line
    my $path = value($grep ? 'path' : 'file_path');
    return 0 if $path !~ m{^/} || $path =~ m{//|/\.\.?(?:/|$)} || "$path/" =~ credential();
    for (my $at = $path; length $at; $at =~ s{/[^/]*$}{}) { return 0 if -l $at }  # a link can name a credential file
    1;
}

# A page to stamp, or a note from a review page for this session.
sub page { my $sid = value('session_id'); $in =~ /\.htm/ || $sid =~ m{/} || -e "$ENV{HOME}/.local/state/page-author/waiting/$sid" }

sub edit { $in !~ /CC_ALLOW_|\\u00[2-7]|"tool_name"\s*:\s*"mcp__/ && !page() }

sub scan {
    die if $in =~ /\\u00[2-7]/;
    my $config = config();
    my @own = map { (strings($_))[0] } $config =~ /"prefix"\s*:\s*("(?:[^"\\]|\\.)*")/gs;
    die if !@own && $config =~ /"secret_patterns"/;
    my $prefix = join '|', @own, 'whsec_', '[sr]k_(?:live|test)_', 'gh[pousr]_', 'github_pat_', 'sk-(?:proj|svcacct|admin|ant)-',
        'sk-[A-Za-z0-9]{20}T3', 'AIza', 'glpat-', 'AKIA', 'xox[abprs]-', 'https:..hooks\.slack\.com', '[0-9]{8,10}:AA';
    $in !~ /(?:(?<![A-Za-z0-9_])|(?<=\\[nrtbf])|(?<=\\u[0-9A-Fa-f]{4}))(?:$prefix)/;  # a word boundary, or a JSON escape before the prefix
}
