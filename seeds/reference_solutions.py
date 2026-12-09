"""Reference C++ solutions, used by tests to prove every seeded challenge is solvable
and that its test cases are correct (compiled with a real g++)."""
HEADER = "#include <bits/stdc++.h>\nusing namespace std;\n"
SOLUTIONS = {
"hello-world": 'int main(){cout<<"Hello, World!"<<endl;}',
"add-two-numbers": 'int main(){long long a,b;cin>>a>>b;cout<<a+b;}',
"even-or-odd": 'int main(){int n;cin>>n;cout<<(n%2==0?"Even":"Odd");}',
"largest-of-three-numbers": 'int main(){long long a,b,c;cin>>a>>b>>c;cout<<max({a,b,c});}',
"factorial": 'int main(){int n;cin>>n;long long r=1;for(int i=2;i<=n;i++)r*=i;cout<<r;}',
"sum-of-1-to-n": 'int main(){long long n,s=0;cin>>n;for(long long i=1;i<=n;i++)s+=i;cout<<s;}',
"square-function": 'int sq(int x){return x*x;}int main(){int x;cin>>x;cout<<sq(x);}',
"largest-array-element": 'int main(){int n;cin>>n;long long b=LLONG_MIN,x;while(n--){cin>>x;b=max(b,x);}cout<<b;}',
"reverse-a-string": 'int main(){string s;cin>>s;reverse(s.begin(),s.end());cout<<s;}',
"palindrome-check": 'int main(){string s;cin>>s;string r=s;reverse(r.begin(),r.end());cout<<(s==r?"Yes":"No");}',
"fibonacci-number": 'int main(){int n;cin>>n;long long a=0,b=1;while(n--){long long t=a+b;a=b;b=t;}cout<<a;}',
"prime-number": 'int main(){int n;cin>>n;bool p=n>=2;for(int i=2;i*i<=n;i++)if(n%i==0)p=false;cout<<(p?"Yes":"No");}',
"reverse-a-number": 'int main(){long long n,r=0;cin>>n;while(n>0){r=r*10+n%10;n/=10;}cout<<r;}',
"sum-of-array-elements": 'int main(){int n;cin>>n;long long s=0,x;while(n--){cin>>x;s+=x;}cout<<s;}',
"count-vowels": 'int main(){string s;cin>>s;int c=0;for(char ch:s)if(string("aeiou").find(ch)!=string::npos)c++;cout<<c;}',
"positive-negative-or-zero": 'int main(){long long n;cin>>n;cout<<(n>0?"Positive":n<0?"Negative":"Zero");}',
"gcd-of-two-numbers": 'int main(){long long a,b;cin>>a>>b;cout<<__gcd(a,b);}',
"count-even-numbers": 'int main(){int n,c=0,x;cin>>n;while(n--){cin>>x;if(x%2==0)c++;}cout<<c;}',
"count-digits": 'int main(){long long n;cin>>n;int c=0;do{c++;n/=10;}while(n>0);cout<<c;}',
"maximum-of-two-numbers": 'int main(){long long a,b;cin>>a>>b;cout<<max(a,b);}',
}
