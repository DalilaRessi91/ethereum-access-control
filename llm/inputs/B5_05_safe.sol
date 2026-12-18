// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

import "@openzeppelin/contracts/utils/cryptography/ECDSA.sol";

contract Voucher {
    address public signer;
    mapping(bytes32 => bool) public usedDigests;

    constructor() payable {
        signer = msg.sender;
    }

    function redeem(address payable to, uint256 amount, bytes calldata signature) external {
        bytes32 digest = keccak256(abi.encodePacked(address(this), block.chainid, to, amount));
        require(!usedDigests[digest], "used");
        usedDigests[digest] = true;
        (bytes32 r, bytes32 s, uint8 v) = abi.decode(signature, (bytes32, bytes32, uint8));
        require(ECDSA.recover(digest, v, r, s) == signer, "bad signature");
        to.transfer(amount);
    }
}
