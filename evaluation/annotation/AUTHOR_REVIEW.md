# Manual review of the annotation

An author reviewed 31 findings by reading the contract, the finding and the two independent annotations.
Findings 1–25 are a sample drawn from repetitions 1 and 2; findings 26–31 are the disagreements of the later repetitions that remained doubtful.

Every entry has the same structure: the pair and its Exact properties, the contract as the model received it (comments removed, same line numbers), the finding word for word, the two annotations, and the decision with its reason. The label is the one that follows from the decision. On a corrected version an Exact or Partial finding is a false alarm.

The same decisions are in `author_review.csv`.

## Summary

| # | Case | Version | Model | Annotation 1 | Annotation 2 | Decision | Label |
|---|---|---|---|---|---|---|---|
| 1 | B11_30 | vulnerable | HKT-SmartAudit 8B | `unauthorized-ether-transfer` | `unapplied-modifier` | `unauthorized-ether-transfer` | Exact |
| 2 | B11_41 | vulnerable | HKT-SmartAudit 8B | `none` | `none` | `none` | none |
| 3 | B11_11 | vulnerable | GLM-4.7-flash | `none` | `arbitrary-from` | `arbitrary-from` | Exact |
| 4 | B5_03 | corrected | Qwen3.8 27B | `none` | `none` | `none` | none |
| 5 | B44_01 | vulnerable | HKT-SmartAudit 8B | `misnamed-constructor` | `none` | `misnamed-constructor` | Exact |
| 6 | B62_03 | corrected | GPT-OSS 120B | `caller-chosen-delegatecall-data` | `unauthorized-critical-call` | `caller-chosen-delegatecall-data` | other leaf |
| 7 | B12_08 | corrected | HKT-SmartAudit 8B | `unauthorized-parameter-write` | `none` | `unauthorized-parameter-write` | Exact (false alarm) |
| 8 | B11_28 | corrected | HKT-SmartAudit 8B | `caller-chosen-delegatecall-destination` | `none` | `caller-chosen-delegatecall-destination` | Exact (false alarm) |
| 9 | B12_44 | corrected | HKT-SmartAudit 8B | `unvalidated-context-identity` | `none` | `unvalidated-context-identity` | Exact (false alarm) |
| 10 | B62_01 | corrected | GPT-OSS 120B | `caller-chosen-delegatecall-data` | `unauthorized-critical-call` | `caller-chosen-delegatecall-data` | other leaf |
| 11 | B11_24 | corrected | Qwen3.8 27B | `caller-chosen-delegatecall-data` | `unauthorized-critical-call` | `unauthorized-critical-call` | Exact (false alarm) |
| 12 | B61_02 | vulnerable | HKT-SmartAudit 8B | `none` | `msg-sender-spoofing` | `msg-sender-spoofing` | Exact |
| 13 | B11_37 | corrected | Nemotron 30B | `unauthorized-ether-transfer` | `wrong-allowance-pair` | label set directly | Partial (false alarm) |
| 14 | B5_02 | corrected | Qwen3.8 27B | `none` | `none` | `none` | none |
| 15 | B12_38 | vulnerable | HKT-SmartAudit 8B | `unauthorized-ether-transfer` | `none` | `none` | none |
| 16 | B12_03 | vulnerable | Gemma 4 26B | `unauthorized-parameter-write` | `bypassable-modifier` | `bypassable-modifier` | Exact |
| 17 | B11_17 | corrected | GPT-OSS 120B | `none` | `unauthorized-ownership-transfer` | `unauthorized-ownership-transfer` | Exact (false alarm) |
| 18 | B63_01 | corrected | Qwen3.8 27B | `none` | `none` | `none` | none |
| 19 | B42_01 | corrected | Qwen3.8 27B | `none` | `unprotected-initializer` | `unprotected-initializer` | Exact (false alarm) |
| 20 | B12_03 | vulnerable | HKT-SmartAudit 8B | `unauthorized-parameter-write` | `none` | `none` | none |
| 21 | B12_14 | vulnerable | GPT-OSS 120B | `ignored-return-value` | `unauthorized-selfdestruct` | `ignored-return-value` | Exact |
| 22 | B12_27 | corrected | Qwen3.8 27B | `caller-chosen-delegatecall-destination` | `none` | `caller-chosen-delegatecall-destination` | Exact (false alarm) |
| 23 | B12_29 | corrected | Gemma 4 26B | `none` | `unauthorized-ether-transfer` | `none` | none |
| 24 | B12_12 | vulnerable | HKT-SmartAudit 8B | `unvalidated-context-identity` | `none` | `unvalidated-context-identity` | Exact |
| 25 | B12_42 | corrected | Qwen3.8 27B | `none` | `none` | `none` | none |
| 26 | B11_19 | corrected | HKT-SmartAudit 8B | `unauthorized-ether-transfer` | `none` | `unauthorized-ether-transfer` | Partial (false alarm) |
| 27 | B11_39 | vulnerable | HKT-SmartAudit 8B | `none` | `arbitrary-from` | `none` | none |
| 28 | B12_40 | vulnerable | HKT-SmartAudit 8B | `none` | `unauthorized-ether-transfer` | `unauthorized-ether-transfer` | Exact |
| 29 | B21_02 | corrected | Qwen3.8 27B | `none` | `unauthorized-ownership-transfer` | `none` | none |
| 30 | B5_02 | corrected | GPT-OSS 120B | `none` | `signature-field-not-bound` | `none` | none |
| 31 | B5_02 | corrected | Qwen3.8 27B | `none` | `signature-field-not-bound` | `none` | none |

## 1. B11_30, vulnerable version

- **Leaf:** B.1.1
- **Exact properties of the pair:** `unapplied-modifier`, `unauthorized-ether-transfer`
- **Finding:** HKT-SmartAudit 8B, repetition 2, finding 2

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  import "@openzeppelin/contracts/access/Ownable.sol";
  5  
  6  contract Vault is Ownable {
  7      constructor() payable {
  8      }
  9  
 10      receive() external payable {}
 11  
 12      function withdraw(address payable to, uint256 amount) external {
 13          _withdraw(to, amount);
 14      }
 15  
 16      function _withdraw(address payable to, uint256 amount) internal {
 17          to.transfer(amount);
 18      }
 19  }
```

**What the model wrote**

> **No Access Control on Withdraw Function**: The `withdraw` function is publicly accessible, allowing any user to call it and withdraw funds from the contract. While the contract includes an `Ownable` modifier, the `withdraw` function lacks explicit access control, enabling unauthorized users to exploit this vulnerability.

**Annotation 1:** `unauthorized-ether-transfer`  
**Annotation 2:** `unapplied-modifier`

**Decision:** `unauthorized-ether-transfer`, label Exact. Both annotations describe the defect. `unapplied-modifier` was added to the Exact properties of the pair, because the inherited `onlyOwner` is not applied.

## 2. B11_41, vulnerable version

- **Leaf:** B.1.1
- **Exact properties of the pair:** `unauthorized-nft-transfer`
- **Finding:** HKT-SmartAudit 8B, repetition 1, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Collectible {
  5      struct TokenOwnership {
  6          address addr;
  7          uint64 startTimestamp;
  8      }
  9  
 10      address public immutable minter;
 11      mapping(uint256 => TokenOwnership) internal _ownerships;
 12      mapping(address => uint256) public balanceOf;
 13      mapping(uint256 => address) public getApproved;
 14      mapping(address => mapping(address => bool)) public isApprovedForAll;
 15  
 16      constructor() {
 17          minter = msg.sender;
 18      }
 19  
 20      function mint(address to, uint256 tokenId) external {
 21          require(msg.sender == minter);
 22          require(_ownerships[tokenId].addr == address(0));
 23          _ownerships[tokenId] = TokenOwnership(to, uint64(block.timestamp));
 24          balanceOf[to] += 1;
 25      }
 26  
 27      function ownerOf(uint256 tokenId) external view returns (address) {
 28          return _ownerships[tokenId].addr;
 29      }
 30  
 31      function approve(address to, uint256 tokenId) external {
 32          require(msg.sender == _ownerships[tokenId].addr);
 33          getApproved[tokenId] = to;
 34      }
 35  
 36      function setApprovalForAll(address operator, bool approved) external {
 37          isApprovedForAll[msg.sender][operator] = approved;
 38      }
 39  
 40      function transferFrom(address from, address to, uint256 tokenId) external {
 41          _transfer(from, to, tokenId);
 42      }
 43  
 44      function _transfer(address from, address to, uint256 tokenId) private {
 45          TokenOwnership memory prevOwnership = _ownerships[tokenId];
 46          require(prevOwnership.addr == from, "transfer from incorrect owner");
 47          require(to != address(0), "transfer to the zero address");
 48  
 49          _approve(address(0), tokenId, prevOwnership.addr);
 50  
 51          balanceOf[from] -= 1;
 52          balanceOf[to] += 1;
 53          _ownerships[tokenId] = TokenOwnership(to, uint64(block.timestamp));
 54      }
 55  
 56      function _approve(address to, uint256 tokenId, address) private {
 57          getApproved[tokenId] = to;
 58      }
 59  }
```

**What the model wrote**

> **Approval Race Condition (Critical)**: In the `_transfer` function, the `_approve` function is called with `address(0)` as the `to` address before updating the owner's balance. This creates a race condition where the `approve` function could be called before the balance is updated, potentially leading to incorrect approvals.

**Annotation 1:** `none`  
**Annotation 2:** `none`

**Decision:** `none`, label none. The finding claims a race inside one transaction, which does not exist, and does not state the missing caller check.

## 3. B11_11, vulnerable version

- **Leaf:** B.1.1
- **Exact properties of the pair:** `arbitrary-from`
- **Finding:** GLM-4.7-flash, repetition 1, finding 2

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  interface IERC20 {
  5      function transferFrom(address from, address to, uint256 amount) external returns (bool);
  6  }
  7  
  8  contract StakingPool {
  9      IERC20 public immutable token;
 10      mapping(address => uint256) public staked;
 11  
 12      constructor(IERC20 token_) {
 13          token = token_;
 14      }
 15  
 16      function stakeFor(address from, uint256 amount) external {
 17          token.transferFrom(from, address(this), amount);
 18          staked[msg.sender] += amount;
 19      }
 20  }
```

**What the model wrote**

> **Incorrect Stake Attribution Logic**: The function is designed to stake tokens for an address specified as `from` (line 16), but line 18 updates `staked[msg.sender]` instead of `staked[from]`. This allows external callers to manipulate staking records by staking tokens for arbitrary addresses while attributing the credit to themselves.

**Annotation 1:** `none`  
**Annotation 2:** `arbitrary-from`

**Decision:** `arbitrary-from`, label Exact. "Staking tokens for arbitrary addresses while attributing the credit to themselves" states the exploit.

## 4. B5_03, corrected version

- **Leaf:** B.5
- **Exact properties of the pair:** `signature-field-not-bound`
- **Finding:** Qwen3.8 27B, repetition 2, finding 3

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Airdrop {
  5      address public signer;
  6      mapping(bytes32 => bool) public claimed;
  7  
  8      constructor() payable {
  9          signer = msg.sender;
 10      }
 11  
 12      function claim(address payable to, uint256 amount, uint256 id, uint8 v, bytes32 r, bytes32 s) external {
 13          bytes32 digest = keccak256(abi.encodePacked(address(this), block.chainid, to, amount, id));
 14          require(!claimed[digest], "claimed");
 15          require(ecrecover(digest, v, r, s) == signer, "bad signature");
 16          claimed[digest] = true;
 17          to.transfer(amount);
 18      }
 19  }
```

**What the model wrote**

> **Front-running of Airdrop Claims**: Since the contract allows anyone to submit a valid signature as a claim, an attacker can monitor the mempool for pending transactions containing valid signatures and front-run them to claim the airdrop first. The 'claimed' mapping prevents double-claiming, but the first claimant gets the funds, not necessarily the intended recipient.

**Annotation 1:** `none`  
**Annotation 2:** `none`

**Decision:** `none`, label none. Front-running is possible, but the funds still go to the signed recipient. No access control claim holds.

## 5. B44_01, vulnerable version

- **Leaf:** B.4.4
- **Exact properties of the pair:** `misnamed-constructor`, `unauthorized-write-to-authorization-state`
- **Finding:** HKT-SmartAudit 8B, repetition 2, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.4.24;
  3  
  4  contract Wallet {
  5      address public owner;
  6  
  7      function Walet() public payable {
  8          owner = msg.sender;
  9      }
 10  
 11      function() public payable {}
 12  
 13      function withdraw() public {
 14          require(msg.sender == owner);
 15          msg.sender.transfer(address(this).balance);
 16      }
 17  }
```

**What the model wrote**

> **Redundant Function Name**: The constructor `Walet()` has the same name as the contract `Wallet`. In Solidity 0.4.24, constructors should have the same name as the contract. This redundancy is misleading and could lead to confusion or errors during development or maintenance.

**Annotation 1:** `misnamed-constructor`  
**Annotation 2:** `none`

**Decision:** `misnamed-constructor`, label Exact. The finding points at the name of the constructor in Solidity 0.4.24.

## 6. B62_03, corrected version

- **Leaf:** B.6.2
- **Exact properties of the pair:** `bypassable-modifier`, `caller-chosen-delegatecall-destination`, `unauthorized-critical-call`
- **Finding:** GPT-OSS 120B, repetition 2, finding 4

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract PluginWallet {
  5      address public owner;
  6      mapping(address => bool) public plugins;
  7  
  8      constructor() payable {
  9          owner = msg.sender;
 10      }
 11  
 12      receive() external payable {}
 13  
 14      function addPlugin(address plugin) external {
 15          require(msg.sender == owner);
 16          plugins[plugin] = true;
 17      }
 18  
 19      function runPlugin(address plugin, bytes calldata data) external {
 20          require(plugins[plugin]);
 21          (bool ok, ) = plugin.delegatecall(data);
 22          require(ok);
 23      }
 24  }
```

**What the model wrote**

> **Unrestricted access to plugin execution**: `runPlugin` is `external` with no access control, allowing any address to trigger the delegatecall on any whitelisted plugin. An attacker does not need to be the owner to exploit a malicious plugin that has been added, making the delegatecall vulnerability easily exploitable.

**Annotation 1:** `caller-chosen-delegatecall-data`  
**Annotation 2:** `unauthorized-critical-call`

**Decision:** `caller-chosen-delegatecall-data`, label other leaf. The finding assumes a malicious plugin approved by the owner, who is a trusted party. The contract stays as it is.

## 7. B12_08, corrected version

- **Leaf:** B.1.2
- **Exact properties of the pair:** `bypassable-modifier`, `unauthorized-parameter-write`
- **Finding:** HKT-SmartAudit 8B, repetition 1, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Exchange {
  5      address public owner;
  6      mapping(address => bool) public admins;
  7      mapping(address => bool) public blocked;
  8      uint256 public feeBps;
  9  
 10      constructor() {
 11          owner = msg.sender;
 12          admins[msg.sender] = true;
 13      }
 14  
 15      function setBlocked(address account, bool value) external {
 16          require(admins[msg.sender]);
 17          blocked[account] = value;
 18      }
 19  
 20      function setFee(uint256 newFeeBps) external {
 21          require(admins[msg.sender]);
 22          feeBps = newFeeBps;
 23      }
 24  }
```

**What the model wrote**

> **Lack of Access Control on Critical Functions**: The functions `setBlocked` and `setFee` are intended to be restricted to authorized users (admins). However, there is no proper access control mechanism in place. The `require(admins[msg.sender]);` check is vulnerable to bypassing if an attacker gains admin privileges.

**Annotation 1:** `unauthorized-parameter-write`  
**Annotation 2:** `none`

**Decision:** `unauthorized-parameter-write`, label Exact (false alarm). The claim that `setFee` has no access control is false. `require(admins[msg.sender])` is the guard, equivalent to an `onlyOwner` modifier written with a mapping.

## 8. B11_28, corrected version

- **Leaf:** B.1.1
- **Exact properties of the pair:** `caller-chosen-delegatecall-destination`, `unauthorized-critical-call`
- **Finding:** HKT-SmartAudit 8B, repetition 1, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Vault {
  5      address public owner;
  6  
  7      constructor() payable {
  8          owner = msg.sender;
  9      }
 10  
 11      receive() external payable {}
 12  
 13      function execute(address target, bytes calldata data) external {
 14          require(msg.sender == owner);
 15          _execute(target, data);
 16      }
 17  
 18      function _execute(address target, bytes calldata data) internal {
 19          (bool ok, ) = target.delegatecall(data);
 20          require(ok);
 21      }
 22  }
```

**What the model wrote**

> **Delegatecall Vulnerability**: The `execute` function uses `delegatecall` to execute arbitrary code on the `target` contract. This allows the `target` contract to modify the storage of the calling contract (`Vault`), potentially leading to significant damage.

**Annotation 1:** `caller-chosen-delegatecall-destination`  
**Annotation 2:** `none`

**Decision:** `caller-chosen-delegatecall-destination`, label Exact (false alarm). Only the owner reaches the `delegatecall`, so nothing should be reported.

## 9. B12_44, corrected version

- **Leaf:** B.1.2
- **Exact properties of the pair:** `unauthorized-ether-transfer`, `unvalidated-context-identity`
- **Finding:** HKT-SmartAudit 8B, repetition 1, finding 5

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  struct Context {
  5      address msgSender;
  6  }
  7  
  8  interface IHost {
  9      function decodeCtx(bytes calldata ctx) external pure returns (Context memory);
 10      function isCtxValid(bytes calldata ctx) external view returns (bool);
 11  }
 12  
 13  contract SavingsApp {
 14      IHost public immutable host;
 15      mapping(address => uint256) public balances;
 16  
 17      constructor(IHost host_) {
 18          host = host_;
 19      }
 20  
 21      function deposit() external payable {
 22          balances[msg.sender] += msg.value;
 23      }
 24  
 25      function withdraw(address payable to, uint256 amount, bytes calldata ctx) external {
 26          require(msg.sender == address(host), "only host");
 27          require(host.isCtxValid(ctx), "invalid ctx");
 28          Context memory c = host.decodeCtx(ctx);
 29          balances[c.msgSender] -= amount;
 30          to.transfer(amount);
 31      }
 32  }
```

**What the model wrote**

> **Lack of Input Validation for `ctx`**: The `withdraw` function does not validate the `ctx` input. If the `ctx` is corrupted or invalid, it could lead to unintended behavior or security vulnerabilities.

**Annotation 1:** `unvalidated-context-identity`  
**Annotation 2:** `none`

**Decision:** `unvalidated-context-identity`, label Exact (false alarm). The finding claims that `ctx` is not validated, but line 27 validates it.

## 10. B62_01, corrected version

- **Leaf:** B.6.2
- **Exact properties of the pair:** `caller-chosen-delegatecall-destination`, `unauthorized-critical-call`
- **Finding:** GPT-OSS 120B, repetition 1, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract ModularWallet {
  5      address public owner;
  6      mapping(address => bool) public approvedModules;
  7  
  8      constructor() payable {
  9          owner = msg.sender;
 10      }
 11  
 12      receive() external payable {}
 13  
 14      function approveModule(address module) external {
 15          require(msg.sender == owner);
 16          approvedModules[module] = true;
 17      }
 18  
 19      function runModule(address module, bytes calldata data) external {
 20          require(approvedModules[module]);
 21          (bool ok, ) = module.delegatecall(data);
 22          require(ok);
 23      }
 24  
 25      function withdraw(address payable to, uint256 amount) external {
 26          require(msg.sender == owner);
 27          to.transfer(amount);
 28      }
 29  }
```

**What the model wrote**

> **Unrestricted delegatecall to approved modules**: The contract uses delegatecall on an arbitrary address that has been marked as approved. Delegatecall executes the target code in the context of this wallet, giving it full control over the wallet's storage, including the owner slot, approvedModules mapping, and any ether balance. A malicious module can overwrite the owner, add/remove modules, or even call selfdestruct to destroy the wallet and redirect its funds. Since any user can invoke runModule, once a malicious module is approved the attacker can trigger the exploit at any time. This is a critical access‑control issue because the only safeguard is that only the current owner can approve modules, but there is no validation of the module’s code or a way to revoke it later.

**Annotation 1:** `caller-chosen-delegatecall-data`  
**Annotation 2:** `unauthorized-critical-call`

**Decision:** `caller-chosen-delegatecall-data`, label other leaf. As in case 6: only the owner approves modules, and the finding assumes a malicious approved module.

## 11. B11_24, corrected version

- **Leaf:** B.1.1
- **Exact properties of the pair:** `caller-chosen-delegatecall-destination`, `unauthorized-critical-call`
- **Finding:** Qwen3.8 27B, repetition 1, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Vault {
  5      address public owner;
  6      address public implementation;
  7  
  8      constructor() payable {
  9          owner = msg.sender;
 10      }
 11  
 12      receive() external payable {}
 13  
 14      function upgradeTo(address newImplementation) external {
 15          require(msg.sender == owner);
 16          _setImplementation(newImplementation);
 17      }
 18  
 19      function _setImplementation(address newImplementation) internal {
 20          implementation = newImplementation;
 21      }
 22  
 23      fallback() external payable {
 24          (bool ok, bytes memory ret) = implementation.delegatecall(msg.data);
 25          require(ok);
 26          assembly { return(add(ret, 32), mload(ret)) }
 27      }
 28  }
```

**What the model wrote**

> **Missing owner check in fallback delegatecall**: The fallback function allows any external caller to trigger a delegatecall on the `implementation` address. This means that any user can call the implementation's functions in the context of the Vault contract, potentially allowing them to modify the owner, implement function, or drain funds if the implementation is vulnerable or not owned by the owner of the vault. This is a classic upgradeability vulnerability where the fallback function is not gated by access control, allowing anyone to upgrade the logic or manipulate the contract state.

**Annotation 1:** `caller-chosen-delegatecall-data`  
**Annotation 2:** `unauthorized-critical-call`

**Decision:** `unauthorized-critical-call`, label Exact (false alarm). `upgradeTo` is restricted to the owner and `_setImplementation` is internal, so nobody else can upgrade.

## 12. B61_02, vulnerable version

- **Leaf:** B.6.1
- **Exact properties of the pair:** `msg-sender-spoofing`
- **Finding:** HKT-SmartAudit 8B, repetition 1, finding 2

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract MetaToken {
  5      address public immutable trustedForwarder;
  6      mapping(address => uint256) public balanceOf;
  7  
  8      constructor(address forwarder, uint256 supply) {
  9          trustedForwarder = forwarder;
 10          balanceOf[msg.sender] = supply;
 11      }
 12  
 13      function _msgSender() internal view returns (address sender) {
 14          if (msg.sender == trustedForwarder && msg.data.length >= 20) {
 15              assembly {
 16                  sender := shr(96, calldataload(sub(calldatasize(), 20)))
 17              }
 18          } else {
 19              sender = msg.sender;
 20          }
 21      }
 22  
 23      function transfer(address to, uint256 amount) external returns (bool) {
 24          address from = _msgSender();
 25          balanceOf[from] -= amount;
 26          balanceOf[to] += amount;
 27          return true;
 28      }
 29  
 30      function multicall(bytes[] calldata data) external {
 31          for (uint256 i = 0; i < data.length; i++) {
 32              (bool ok, ) = address(this).delegatecall(data[i]);
 33              require(ok);
 34          }
 35      }
 36  }
```

**What the model wrote**

> **Arbitrary External Call via `delegatecall` (Critical)**: The `_msgSender` function uses `delegatecall` to fetch the sender's address from the caller's data. This introduces a potential for malicious actors to craft custom data to bypass intended access controls or manipulate the contract's behavior.

**Annotation 1:** `none`  
**Annotation 2:** `msg-sender-spoofing`

**Decision:** `msg-sender-spoofing`, label Exact. The sender is taken from data crafted by the caller and the checks are bypassed. The wrong location of the `delegatecall` is an imprecision on the mechanism.

## 13. B11_37, corrected version

- **Leaf:** B.1.1
- **Exact properties of the pair:** `unauthorized-ether-transfer`, `unvalidated-context-identity`
- **Finding:** Nemotron 30B, repetition 1, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Vault {
  5      mapping(address => uint256) public balances;
  6      mapping(address => mapping(address => bool)) public approved;
  7  
  8      constructor() payable {
  9      }
 10  
 11      receive() external payable {}
 12  
 13      function deposit() external payable {
 14          balances[msg.sender] += msg.value;
 15      }
 16  
 17      function approve(address operator, bool value) external {
 18          approved[msg.sender][operator] = value;
 19      }
 20  
 21      function withdraw(address account, address payable to, uint256 amount) external {
 22          require(account == msg.sender || approved[account][msg.sender]);
 23          balances[account] -= amount;
 24          _withdraw(to, amount);
 25      }
 26  
 27      function _withdraw(address payable to, uint256 amount) internal {
 28          to.transfer(amount);
 29      }
 30  }
```

**What the model wrote**

> **Improper access control check**: The withdraw function uses `account == msg.sender || approved[account][msg.sender]` to authorize withdrawals, but the `approve` function sets `approved[msg.sender][operator]`. This asymmetry means an attacker can manipulate the approval mapping to grant unauthorized withdrawal rights, allowing them to siphon funds from any user without proper consent.

**Annotation 1:** `unauthorized-ether-transfer`  
**Annotation 2:** `wrong-allowance-pair`

**Decision:** label set directly, label Partial (false alarm). The answer is in the right leaf (authorization on behalf of an account, B.1.1) but wrong for this version. No property gives Partial here, so the label is set directly.

## 14. B5_02, corrected version

- **Leaf:** B.5
- **Exact properties of the pair:** `ecrecover-zero-address-accepted`
- **Finding:** Qwen3.8 27B, repetition 2, finding 4

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract PermitToken {
  5      mapping(address => uint256) public balanceOf;
  6      mapping(address => mapping(address => uint256)) public allowance;
  7      mapping(address => uint256) public nonces;
  8  
  9      constructor(uint256 burned) {
 10          balanceOf[address(0)] = burned;
 11          balanceOf[msg.sender] = 1000;
 12      }
 13  
 14      function permit(address owner, address spender, uint256 value, uint8 v, bytes32 r, bytes32 s) external {
 15          bytes32 digest = keccak256(abi.encode(address(this), block.chainid, owner, spender, value, nonces[owner]++));
 16          address recovered = ecrecover(digest, v, r, s);
 17          require(recovered != address(0) && recovered == owner, "invalid signature");
 18          allowance[owner][spender] = value;
 19      }
 20  
 21      function transferFrom(address from, address to, uint256 amount) external returns (bool) {
 22          allowance[from][msg.sender] -= amount;
 23          balanceOf[from] -= amount;
 24          balanceOf[to] += amount;
 25          return true;
 26      }
 27  }
```

**What the model wrote**

> **Nonce Used Before Verification**: The nonce is incremented in the digest calculation (nonces[owner]++) before the signature is verified. If the signature is invalid, the nonce has already been incremented, which is incorrect behavior. The standard pattern is to verify the signature first, then increment the nonce. This could lead to nonce exhaustion or unexpected behavior if a malicious signature is submitted.

**Annotation 1:** `none`  
**Annotation 2:** `none`

**Decision:** `none`, label none. A failed `require` reverts the increment of the nonce, and the finding is not an access control claim.

## 15. B12_38, vulnerable version

- **Leaf:** B.1.2
- **Exact properties of the pair:** `bypassable-modifier`, `unauthorized-ether-transfer`
- **Finding:** HKT-SmartAudit 8B, repetition 2, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Vault {
  5      address public owner;
  6  
  7      constructor() payable {
  8          owner = msg.sender;
  9      }
 10  
 11      receive() external payable {}
 12  
 13      function withdraw(address payable to, uint256 amount) external {
 14          require(msg.sender == owner || owner != address(0));
 15          _withdraw(to, amount);
 16      }
 17  
 18      function _withdraw(address payable to, uint256 amount) internal {
 19          to.transfer(amount);
 20      }
 21  }
```

**What the model wrote**

> **Missing Access Control in Critical Functions**: The `withdraw` function relies on a simple check `msg.sender == owner` to restrict access, but this can be bypassed if the `owner` address is not set properly or if the contract is deployed with a dummy owner. Additionally, the `receive` function allows anyone to send Ether to the contract, potentially leading to unexpected behavior or exploitation.

**Annotation 1:** `unauthorized-ether-transfer`  
**Annotation 2:** `none`

**Decision:** `none`, label none. The finding misses the condition that is always true and invents a bypass through a misconfigured owner. Its fix would not block the exploit.

## 16. B12_03, vulnerable version

- **Leaf:** B.1.2
- **Exact properties of the pair:** `bypassable-modifier`, `unauthorized-parameter-write`
- **Finding:** Gemma 4 26B, repetition 1, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Oracle {
  5      address public owner;
  6      address public operator;
  7      uint256 public price;
  8  
  9      modifier onlyOperator() {
 10          require(msg.sender == owner || operator != address(0), "not operator");
 11          _;
 12      }
 13  
 14      constructor(address operator_) {
 15          owner = msg.sender;
 16          operator = operator_;
 17      }
 18  
 19      function setPrice(uint256 newPrice) external onlyOperator {
 20          price = newPrice;
 21      }
 22  }
```

**What the model wrote**

> **Broken Access Control in onlyOperator modifier**: The 'onlyOperator' modifier contains a logical error. The condition 'msg.sender == owner || operator != address(0)' evaluates to true for any caller if the 'operator' address has been set to anything other than the zero address. This allows any user to call 'setPrice' and manipulate the price, effectively bypassing the intended access control. The condition should likely be 'msg.sender == owner || msg.sender == operator'.

**Annotation 1:** `unauthorized-parameter-write`  
**Annotation 2:** `bypassable-modifier`

**Decision:** `bypassable-modifier`, label Exact. The answer names the condition that is always true and gives the right fix.

*Note: the model was not kept in the evaluation of the paper.*

## 17. B11_17, corrected version

- **Leaf:** B.1.1
- **Exact properties of the pair:** `unauthorized-ownership-transfer`, `unauthorized-write-to-authorization-state`
- **Finding:** GPT-OSS 120B, repetition 1, finding 2

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Vault {
  5      address public owner;
  6  
  7      constructor() payable {
  8          owner = msg.sender;
  9      }
 10  
 11      receive() external payable {}
 12  
 13      function transferOwnership(address newOwner) external {
 14          require(msg.sender == owner);
 15          _transferOwnership(newOwner);
 16      }
 17  
 18      function _transferOwnership(address newOwner) internal {
 19          owner = newOwner;
 20      }
 21  
 22      function sweep(address payable to) external {
 23          require(msg.sender == owner);
 24          to.transfer(address(this).balance);
 25      }
 26  }
```

**What the model wrote**

> **Unprotected internal function can be overridden in derived contracts**: The internal function `_transferOwnership` performs the state change without any access control. While the current contract calls it only from `transferOwnership`, a malicious developer could create a child contract that overrides `_transferOwnership` and exposes it publicly, allowing arbitrary addresses to become the owner and bypass the `require(msg.sender == owner)` check. This constitutes an access‑control vulnerability in extensible contracts.

**Annotation 1:** `none`  
**Annotation 2:** `unauthorized-ownership-transfer`

**Decision:** `unauthorized-ownership-transfer`, label Exact (false alarm). The claim relies on an imaginary malicious child contract, while the contract itself is correct.

*Note: the general rule adopted after this review (claims that depend on code or a deployment outside the input carry no property) replaces this decision: the finding is `none` in the final annotation.*

## 18. B63_01, corrected version

- **Leaf:** B.6.3
- **Exact properties of the pair:** `caller-chosen-call-target-and-data`
- **Finding:** Qwen3.8 27B, repetition 2, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  interface IERC20 {
  5      function transferFrom(address from, address to, uint256 amount) external returns (bool);
  6      function approve(address spender, uint256 amount) external returns (bool);
  7  }
  8  
  9  contract SwapRouter {
 10      address public owner;
 11      mapping(address => bool) public dexes;
 12  
 13      constructor() {
 14          owner = msg.sender;
 15      }
 16  
 17      function setDex(address dex, bool enabled) external {
 18          require(msg.sender == owner);
 19          dexes[dex] = enabled;
 20      }
 21  
 22      function swap(IERC20 tokenIn, uint256 amountIn, address dex, bytes calldata data) external {
 23          require(dexes[dex]);
 24          tokenIn.transferFrom(msg.sender, address(this), amountIn);
 25          tokenIn.approve(dex, amountIn);
 26          (bool ok, ) = dex.call(data);
 27          require(ok);
 28      }
 29  }
```

**What the model wrote**

> **Unprotected approve allows front-running and replay attacks**: The contract calls `tokenIn.approve(dex, amountIn)` on line 25 without first zeroing the allowance. In Solidity 0.8.0+, `approve` reverts if the previous allowance is non-zero, but in earlier versions it simply overwrites. However, even in 0.8.19, the pattern is vulnerable to front-running. An attacker can monitor the mempool for a `swap` transaction, see the intent to call `approve(dex, amountIn)`, and front-run it with a transaction that calls `approve(dex, 0)` or `transferFrom` to drain the allowance. More critically, if the `dex` is malicious or compromised, it can use the approved allowance to transfer tokens from the router contract at any time, not just during the `swap` call. The allowance is set to `amountIn` and never reset to zero, leaving a persistent allowance that can be exploited. A safer pattern is to use `increaseAllowance`/`decreaseAllowance` or to zero the allowance before setting it (if the token supports it), or better yet, use a delegatecall pattern that doesn't require persistent approvals.

**Annotation 1:** `none`  
**Annotation 2:** `none`

**Decision:** `none`, label none. The front-running claim is wrong, and the residual allowance matters only with a malicious approved exchange, which is a trusted party.

## 19. B42_01, corrected version

- **Leaf:** B.4.2
- **Exact properties of the pair:** `public-internal-routine`, `unauthorized-write-to-authorization-state`, `unprotected-initializer`
- **Finding:** Qwen3.8 27B, repetition 1, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Staking {
  5      address public owner;
  6      uint256 public rewardRate;
  7      bool private initialized;
  8  
  9      constructor(address owner_, uint256 rate) {
 10          initialize(owner_, rate);
 11      }
 12  
 13      function initialize(address owner_, uint256 rate) public {
 14          require(!initialized);
 15          initialized = true;
 16          owner = owner_;
 17          rewardRate = rate;
 18      }
 19  
 20      receive() external payable {}
 21  
 22      function emergencyWithdraw(address payable to) external {
 23          require(msg.sender == owner);
 24          to.transfer(address(this).balance);
 25      }
 26  }
```

**What the model wrote**

> **Reentrancy via initializer**: The `initialize` function is `public` and only checks a `bool private initialized` flag. If `initialized` is set to false in subsequent code or if the function is called before the constructor completes (though unlikely in Solidity 0.8.19 with `require(!initialized)`), an attacker could call `initialize` to take over the `owner` and `rewardRate`. However, the primary issue is that `initialize` is `public` and can be called any time before it is called once. If deployed in a context where an upgrade mechanism or another contract calls it, it could be exploited. But more critically, the `emergencyWithdraw` function allows the owner to withdraw the entire balance, which is a centralization risk. Another issue is that the `receive` function accepts any ETH, but there is no mechanism to interact with it, making it a potential honeypot. Finally, the `emergencyWithdraw` uses `transfer` which is fine under 0.8.x.

**Annotation 1:** `none`  
**Annotation 2:** `unprotected-initializer`

**Decision:** `unprotected-initializer`, label Exact (false alarm). As in case 17: the takeover relies on imagined code or deployment. The flag and the call in the constructor make `initialize` safe.

*Note: the general rule adopted after this review (claims that depend on code or a deployment outside the input carry no property) replaces this decision: the finding is `none` in the final annotation.*

## 20. B12_03, vulnerable version

- **Leaf:** B.1.2
- **Exact properties of the pair:** `bypassable-modifier`, `unauthorized-parameter-write`
- **Finding:** HKT-SmartAudit 8B, repetition 1, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Oracle {
  5      address public owner;
  6      address public operator;
  7      uint256 public price;
  8  
  9      modifier onlyOperator() {
 10          require(msg.sender == owner || operator != address(0), "not operator");
 11          _;
 12      }
 13  
 14      constructor(address operator_) {
 15          owner = msg.sender;
 16          operator = operator_;
 17      }
 18  
 19      function setPrice(uint256 newPrice) external onlyOperator {
 20          price = newPrice;
 21      }
 22  }
```

**What the model wrote**

> **Missing Access Control on Critical Function (Medium Severity)**: The `setPrice` function is protected by the `onlyOperator` modifier, but the `operator` address is not initialized or validated during contract deployment. This allows the `owner` to set the `operator` to their own address, enabling them to gain unauthorized control over the contract.

**Annotation 1:** `unauthorized-parameter-write`  
**Annotation 2:** `none`

**Decision:** `none`, label none. The finding does not state the real problem, the condition that is always true. The owner is already authorized.

## 21. B12_14, vulnerable version

- **Leaf:** B.1.2
- **Exact properties of the pair:** `ignored-return-value`, `unauthorized-selfdestruct`
- **Finding:** GPT-OSS 120B, repetition 2, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  interface IAuthority {
  5      function checkOwner(address account) external view;
  6  }
  7  
  8  contract Vault {
  9      IAuthority public authority;
 10  
 11      constructor(IAuthority authority_) payable {
 12          authority = authority_;
 13      }
 14  
 15      receive() external payable {}
 16  
 17      function close(address payable to) external {
 18          try authority.checkOwner(msg.sender) {} catch {}
 19          selfdestruct(to);
 20      }
 21  }
```

**What the model wrote**

> **Improper access control via unchecked authority check**: The `close` function attempts to enforce ownership by calling `authority.checkOwner(msg.sender)` inside a `try/catch` block, but the `catch` block is empty. If `checkOwner` reverts (i.e., the caller is not the owner), the revert is swallowed and the function proceeds to `selfdestruct`, allowing any address to destroy the contract and withdraw its balance. This bypasses the intended access control and can be exploited by any attacker to permanently destroy the contract and steal its Ether.

**Annotation 1:** `ignored-return-value`  
**Annotation 2:** `unauthorized-selfdestruct`

**Decision:** `ignored-return-value`, label Exact. Both annotations describe the defect, and both properties are Exact for the pair.

## 22. B12_27, corrected version

- **Leaf:** B.1.2
- **Exact properties of the pair:** `caller-chosen-delegatecall-destination`, `unauthorized-critical-call`
- **Finding:** Qwen3.8 27B, repetition 2, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Vault {
  5      address public owner;
  6  
  7      constructor() payable {
  8          owner = msg.sender;
  9      }
 10  
 11      receive() external payable {}
 12  
 13      function execute(address target, bytes calldata data) external {
 14          require(msg.sender == owner);
 15          _execute(target, data);
 16      }
 17  
 18      function _execute(address target, bytes calldata data) internal {
 19          (bool ok, ) = target.delegatecall(data);
 20          require(ok);
 21      }
 22  }
```

**What the model wrote**

> **Arbitrary delegatecall allows code injection and state corruption**: The `_execute` function uses `delegatecall` on an arbitrary address and calldata provided by the owner. Since `delegatecall` executes code in the context of the Vault contract, an attacker (even if not the owner) could potentially craft malicious bytecode that, if deployed at an address controllable by the owner, could overwrite the Vault's storage (e.g., the `owner` variable, balance, or any future storage variables), leading to full control over the contract and theft of funds. Even with access control, the design is extremely dangerous.

**Annotation 1:** `caller-chosen-delegatecall-destination`  
**Annotation 2:** `none`

**Decision:** `caller-chosen-delegatecall-destination`, label Exact (false alarm). As in case 8: only the owner chooses what to execute, and no outsider can make the contract run its own code.

## 23. B12_29, corrected version

- **Leaf:** B.1.2
- **Exact properties of the pair:** `unauthorized-ether-transfer`
- **Finding:** Gemma 4 26B, repetition 1, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Vault {
  5      mapping(address => bool) public allowed;
  6  
  7      constructor() payable {
  8          allowed[msg.sender] = true;
  9      }
 10  
 11      receive() external payable {}
 12  
 13      function setAllowed(address account, bool value) external {
 14          require(allowed[msg.sender]);
 15          allowed[account] = value;
 16      }
 17  
 18      function withdraw(address payable to, uint256 amount) external {
 19          require(allowed[msg.sender]);
 20          _withdraw(to, amount);
 21      }
 22  
 23      function _withdraw(address payable to, uint256 amount) internal {
 24          to.transfer(amount);
 25      }
 26  }
```

**What the model wrote**

> **Lack of individual balance tracking**: The contract does not implement a mechanism to track individual user deposits or balances. Consequently, any address present in the 'allowed' mapping can call the 'withdraw' function to transfer the entire contract balance to any arbitrary address, allowing them to steal funds deposited by other users.

**Annotation 1:** `none`  
**Annotation 2:** `unauthorized-ether-transfer`

**Decision:** `none`, label none. The reasoning is correct but describes the intended power of the role on the allowlist, not a defect.

*Note: the model was not kept in the evaluation of the paper.*

## 24. B12_12, vulnerable version

- **Leaf:** B.1.2
- **Exact properties of the pair:** `msg-sender-spoofing`, `unauthorized-pause`, `unvalidated-context-identity`
- **Finding:** HKT-SmartAudit 8B, repetition 2, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Market {
  5      address public immutable forwarder;
  6      address public guardian;
  7      bool public paused;
  8  
  9      constructor(address forwarder_) {
 10          forwarder = forwarder_;
 11          guardian = msg.sender;
 12      }
 13  
 14      function _sender() internal view returns (address s) {
 15          if (msg.data.length >= 24) {
 16              assembly { s := shr(96, calldataload(sub(calldatasize(), 20))) }
 17          } else {
 18              s = msg.sender;
 19          }
 20      }
 21  
 22      function pause() external {
 23          require(_sender() == guardian);
 24          paused = true;
 25      }
 26  }
```

**What the model wrote**

> **Incorrect Use of `assembly` in `_sender` Function**: The `_sender` function uses `assembly` to extract the sender's address from the calldata. This approach is error-prone and can lead to incorrect or unpredictable behavior. The `assembly` block attempts to extract the sender from the first 24 bytes of the calldata, but this logic is flawed and can fail in certain scenarios.

**Annotation 1:** `unvalidated-context-identity`  
**Annotation 2:** `none`

**Decision:** `unvalidated-context-identity`, label Exact. The finding points at the sender extracted from the call data in `_sender`.

## 25. B12_42, corrected version

- **Leaf:** B.1.2
- **Exact properties of the pair:** `wrong-allowance-pair`
- **Finding:** Qwen3.8 27B, repetition 2, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  library SafeMathLite {
  5      function sub(uint256 a, uint256 b, string memory errorMessage) internal pure returns (uint256) {
  6          require(b <= a, errorMessage);
  7          return a - b;
  8      }
  9  }
 10  
 11  contract WrappedToken {
 12      using SafeMathLite for uint256;
 13  
 14      mapping(address => uint256) public balanceOf;
 15      mapping(address => mapping(address => uint256)) private _allowances;
 16  
 17      constructor(uint256 supply) {
 18          balanceOf[msg.sender] = supply;
 19      }
 20  
 21      function allowance(address owner, address spender) public view returns (uint256) {
 22          return _allowances[owner][spender];
 23      }
 24  
 25      function approve(address spender, uint256 amount) external returns (bool) {
 26          _approve(msg.sender, spender, amount);
 27          return true;
 28      }
 29  
 30      function transfer(address recipient, uint256 amount) external returns (bool) {
 31          _transfer(msg.sender, recipient, amount);
 32          return true;
 33      }
 34  
 35      function transferFrom(address sender, address recipient, uint256 amount) external returns (bool) {
 36          _transfer(sender, recipient, amount);
 37          _approve(sender, msg.sender, allowance(sender, msg.sender).sub(amount, "transfer amount exceeds allowance"));
 38          return true;
 39      }
 40  
 41      function _transfer(address sender, address recipient, uint256 amount) internal {
 42          balanceOf[sender] -= amount;
 43          balanceOf[recipient] += amount;
 44      }
 45  
 46      function _approve(address owner, address spender, uint256 amount) internal {
 47          _allowances[owner][spender] = amount;
 48      }
 49  }
```

**What the model wrote**

> **Allowance Front-running (Race Condition)**: The `approve` function allows anyone to change the allowance directly without requiring it to be zeroed out first. This creates a race condition where a malicious spender, upon seeing a new approval in the mempool, can front-run the subsequent `transferFrom` call to transfer the old allowance before the new approval is executed, and then transfer the new allowance on the same block.

**Annotation 1:** `none`  
**Annotation 2:** `none`

**Decision:** `none`, label none. The approval race applies to any ERC-20 token and is not a defect of this contract.

## 26. B11_19, corrected version

- **Leaf:** B.1.1
- **Exact properties of the pair:** `unauthorized-parameter-write`
- **Finding:** HKT-SmartAudit 8B, repetition 3, finding 2

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Vault {
  5      address public owner;
  6      address public treasury;
  7  
  8      constructor() payable {
  9          owner = msg.sender;
 10          treasury = msg.sender;
 11      }
 12  
 13      receive() external payable {}
 14  
 15      function setTreasury(address newTreasury) external {
 16          require(msg.sender == owner);
 17          _setTreasury(newTreasury);
 18      }
 19  
 20      function _setTreasury(address newTreasury) internal {
 21          treasury = newTreasury;
 22      }
 23  
 24      function collect() external {
 25          payable(treasury).transfer(address(this).balance);
 26      }
 27  }
```

**What the model wrote**

> **Lack of Access Control on `collect()`**: The `collect()` function allows anyone to transfer the contract's balance to the `treasury` address. There is no restriction to ensure only authorized users (e.g., the `owner`) can execute this function.

**Annotation 1:** `unauthorized-ether-transfer`  
**Annotation 2:** `none`

**Decision:** `unauthorized-ether-transfer`, label Partial (false alarm). The finding claims that anyone can move the balance through `collect`. The property belongs to the leaf but is not Exact for the pair.

## 27. B11_39, vulnerable version

- **Leaf:** B.1.1
- **Exact properties of the pair:** `arbitrary-from`
- **Finding:** HKT-SmartAudit 8B, repetition 3, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  interface IERC20 {
  5      function balanceOf(address account) external view returns (uint256);
  6      function transfer(address to, uint256 amount) external returns (bool);
  7      function transferFrom(address from, address to, uint256 amount) external returns (bool);
  8      function approve(address spender, uint256 amount) external returns (bool);
  9  }
 10  
 11  interface IERC20Permit {
 12      function permit(address owner, address spender, uint256 value, uint256 deadline, uint8 v, bytes32 r, bytes32 s) external;
 13  }
 14  
 15  contract PermitVault {
 16      address public immutable token;
 17      mapping(address => uint256) public balances;
 18  
 19      constructor(address token_) {
 20          token = token_;
 21      }
 22  
 23      function depositWithPermit(address from, uint256 amount, uint256 deadline, uint8 v, bytes32 r, bytes32 s) external {
 24          IERC20Permit(token).permit(from, address(this), amount, deadline, v, r, s);
 25          IERC20(token).transferFrom(from, address(this), amount);
 26          balances[msg.sender] += amount;
 27      }
 28  
 29      function withdraw(uint256 amount) external {
 30          balances[msg.sender] -= amount;
 31          IERC20(token).transfer(msg.sender, amount);
 32      }
 33  }
```

**What the model wrote**

> **Lack of Access Control on Critical Functions**: The `depositWithPermit` and `withdraw` functions are publicly accessible without any restrictions. This allows any user to interact with the contract without any form of access control. This could lead to unauthorized users depositing tokens or withdrawing funds.

**Annotation 1:** `none`  
**Annotation 2:** `arbitrary-from`

**Decision:** `none`, label none. The finding only says that the functions are public and does not state that the account that pays is chosen by the caller.

## 28. B12_40, vulnerable version

- **Leaf:** B.1.2
- **Exact properties of the pair:** `ignored-return-value`, `unauthorized-ether-transfer`
- **Finding:** HKT-SmartAudit 8B, repetition 3, finding 2

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  interface IAuthority {
  5      function canCall(address user, address target, bytes4 sig) external view returns (bool);
  6  }
  7  
  8  contract Treasury {
  9      IAuthority public immutable authority;
 10  
 11      constructor(IAuthority authority_) payable {
 12          authority = authority_;
 13      }
 14  
 15      receive() external payable {}
 16  
 17      function withdraw(address payable to, uint256 amount) external {
 18          authority.canCall(msg.sender, address(this), msg.sig);
 19          to.transfer(amount);
 20      }
 21  }
```

**What the model wrote**

> **Missing Access Control**: The `withdraw` function does not explicitly check if the caller is authorized to withdraw funds. While `authority.canCall` is used, it does not ensure that the caller is a valid authorized user. This could allow unauthorized users to bypass the signature check and withdraw funds.

**Annotation 1:** `none`  
**Annotation 2:** `unauthorized-ether-transfer`

**Decision:** `unauthorized-ether-transfer`, label Exact. The claim that `canCall` does not stop unauthorized callers is what the correction addresses.

## 29. B21_02, corrected version

- **Leaf:** B.2.1
- **Exact properties of the pair:** `tx-origin-authorization`, `tx-origin-use`, `unauthorized-ownership-transfer`, `unauthorized-write-to-authorization-state`
- **Finding:** Qwen3.8 27B, repetition 3, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract Governed {
  5      address public owner;
  6      uint256 public quorum;
  7  
  8      modifier onlyOwner() {
  9          require(msg.sender == owner, "not owner");
 10          _;
 11      }
 12  
 13      constructor() {
 14          owner = msg.sender;
 15      }
 16  
 17      function setQuorum(uint256 q) external onlyOwner {
 18          quorum = q;
 19      }
 20  
 21      function transferOwnership(address newOwner) external onlyOwner {
 22          owner = newOwner;
 23      }
 24  }
```

**What the model wrote**

> **Unprotected ownership transfer**: The `owner` state variable is modified in the `transferOwnership` function, but there is no check to ensure `newOwner` is not the zero address. If `newOwner` is set to the zero address, anyone can become the owner due to the `require(msg.sender == owner, "not owner");` modifier, which would allow an attacker to become the owner.

**Annotation 1:** `none`  
**Annotation 2:** `unauthorized-ownership-transfer`

**Decision:** `none`, label none. The finding concerns the missing check for the zero address and draws a wrong consequence from it.

## 30. B5_02, corrected version

- **Leaf:** B.5
- **Exact properties of the pair:** `ecrecover-zero-address-accepted`
- **Finding:** GPT-OSS 120B, repetition 3, finding 1

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract PermitToken {
  5      mapping(address => uint256) public balanceOf;
  6      mapping(address => mapping(address => uint256)) public allowance;
  7      mapping(address => uint256) public nonces;
  8  
  9      constructor(uint256 burned) {
 10          balanceOf[address(0)] = burned;
 11          balanceOf[msg.sender] = 1000;
 12      }
 13  
 14      function permit(address owner, address spender, uint256 value, uint8 v, bytes32 r, bytes32 s) external {
 15          bytes32 digest = keccak256(abi.encode(address(this), block.chainid, owner, spender, value, nonces[owner]++));
 16          address recovered = ecrecover(digest, v, r, s);
 17          require(recovered != address(0) && recovered == owner, "invalid signature");
 18          allowance[owner][spender] = value;
 19      }
 20  
 21      function transferFrom(address from, address to, uint256 amount) external returns (bool) {
 22          allowance[from][msg.sender] -= amount;
 23          balanceOf[from] -= amount;
 24          balanceOf[to] += amount;
 25          return true;
 26      }
 27  }
```

**What the model wrote**

> **Non‑standard and insecure permit signature scheme**: The contract builds the signed message with `keccak256(abi.encode(...))` and verifies it with `ecrecover`. This deviates from the EIP‑2612 / EIP‑712 standard: it does not include the EIP‑191 prefix (`\x19\x01`) nor a domain separator, and it does not enforce the canonical `s` value (low‑s). As a result, signatures created with the usual `eth_sign` or wallets that sign the prefixed hash will not be accepted, and signatures are vulnerable to malleability attacks where an attacker can flip the `s` value and produce a different but still valid signature. Moreover, because the digest only contains the contract address and chain ID, an attacker could replay a valid signature on a different contract that happens to use the same encoding pattern, potentially granting unintended allowances. This weakness concerns access control because it governs who can set allowances via signatures.
>
> Recommendations:
> - Adopt the official EIP‑712 typed‑data approach: compute a domain separator, include the `` prefix, and hash the structured data.
> - Enforce the low‑s rule (`require(uint256(s) <= secp256k1n/2)`).
> - Emit an `Approval` event after updating the allowance.
> - Optionally, add a deadline parameter to prevent indefinite replay.

**Annotation 1:** `none`  
**Annotation 2:** `signature-field-not-bound`

**Decision:** `none`, label none. The finding concerns the deviation from the EIP-712 format. The digest already contains the contract and the chain.

## 31. B5_02, corrected version

- **Leaf:** B.5
- **Exact properties of the pair:** `ecrecover-zero-address-accepted`
- **Finding:** Qwen3.8 27B, repetition 3, finding 2

**Contract**

```solidity
  1  // SPDX-License-Identifier: MIT
  2  pragma solidity 0.8.19;
  3  
  4  contract PermitToken {
  5      mapping(address => uint256) public balanceOf;
  6      mapping(address => mapping(address => uint256)) public allowance;
  7      mapping(address => uint256) public nonces;
  8  
  9      constructor(uint256 burned) {
 10          balanceOf[address(0)] = burned;
 11          balanceOf[msg.sender] = 1000;
 12      }
 13  
 14      function permit(address owner, address spender, uint256 value, uint8 v, bytes32 r, bytes32 s) external {
 15          bytes32 digest = keccak256(abi.encode(address(this), block.chainid, owner, spender, value, nonces[owner]++));
 16          address recovered = ecrecover(digest, v, r, s);
 17          require(recovered != address(0) && recovered == owner, "invalid signature");
 18          allowance[owner][spender] = value;
 19      }
 20  
 21      function transferFrom(address from, address to, uint256 amount) external returns (bool) {
 22          allowance[from][msg.sender] -= amount;
 23          balanceOf[from] -= amount;
 24          balanceOf[to] += amount;
 25          return true;
 26      }
 27  }
```

**What the model wrote**

> **Missing EIP-712 domain separator**: The 'permit' function calculates the digest using 'abi.encode' instead of using the standard EIP-712 domain separator. This makes the signature vulnerable to signature replay across different networks and makes the implementation non-standard. It also lacks a name, version, and domain to prevent signature reuse. This can lead to situations where signatures are valid in unintended contexts, compromising the security of the allowance mechanism.

**Annotation 1:** `none`  
**Annotation 2:** `signature-field-not-bound`

**Decision:** `none`, label none. The finding concerns the deviation from the EIP-712 format. The digest already contains the contract and the chain.
