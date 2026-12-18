// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Voucher {
    address public signer;
    mapping(bytes32 => bool) public usedSignatures;

    constructor() payable {
        signer = msg.sender;
    }

    function redeem(address payable to, uint256 amount, bytes calldata signature) external {
        bytes32 sigHash = keccak256(signature);
        require(!usedSignatures[sigHash], "used");
        usedSignatures[sigHash] = true;
        bytes32 digest = keccak256(abi.encodePacked(address(this), block.chainid, to, amount));
        (bytes32 r, bytes32 s, uint8 v) = abi.decode(signature, (bytes32, bytes32, uint8));
        require(ecrecover(digest, v, r, s) == signer, "bad signature");
        to.transfer(amount);
    }
}
